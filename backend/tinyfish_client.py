"""TinyFish Search + Fetch client with strict subject-relevance filtering (no off-topic hallucinations)."""

from __future__ import annotations

import json
import re
from typing import Any, Awaitable, Callable
from urllib.parse import urlparse
import httpx

from backend.models import CheckableStatement, LedgerRow, TraceSource
from backend.verifier import extract_core_terms, parse_date


ProgressHook = Callable[[str], Awaitable[None]]


class TinyFishError(RuntimeError):
    """Raised when a TinyFish API call fails."""


def _domain_label(url: str) -> str:
    host = urlparse(url).netloc.lower()
    return host.removeprefix("www.") or "Unknown"


def _clean_page_for_sentences(text: str) -> str:
    """Remove markdown code blocks, ASCII art, headings noise, and navigation clutter."""
    # Strip fenced code blocks and ASCII block-drawing lines
    no_code = re.sub(r"```[\s\S]*?```", " ", text)
    kept_lines: list[str] = []
    for raw_line in no_code.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if any(ch in line for ch in ("█", "░", "▓", "▒", "│", "┌", "└")):
            continue
        # Skip pure markdown link lists or short nav breadcrumbs
        if line.startswith(("|", "![", "[![")) or line.count("](") >= 3:
            continue
        line = re.sub(r"^#+\s*", "", line)
        line = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line)
        line = line.replace("**", "").replace("__", "").replace("`", "")
        if len(line) >= 20:
            kept_lines.append(line)
    return re.sub(r"\s+", " ", " ".join(kept_lines)).strip()


def _required_term_hits(text: str, terms: list[str]) -> int:
    low = text.lower()
    return sum(1 for t in terms if re.search(rf"\b{re.escape(t.lower())}\b", low))


def _page_is_relevant(text: str, title: str, statement: CheckableStatement) -> tuple[bool, int]:
    """Verify a page genuinely discusses the statement's core subject terms."""
    terms = extract_core_terms(statement.text)
    if not terms:
        return True, 0
    combined = f"{title}\n{text}"
    hits = _required_term_hits(combined, terms)
    # Require at least 2 core terms when the claim has >=2 terms (or all terms if 1).
    min_needed = 1 if len(terms) == 1 else min(2, len(terms))
    # For 4+ terms, require at least half so generic verbs alone never pass.
    if len(terms) >= 4:
        min_needed = max(2, (len(terms) + 1) // 2)
    return hits >= min_needed, hits


def _best_matching_sentence(text: str, statement: CheckableStatement) -> str:
    """Pick the cleanest, most relevant sentence from fetched page markdown (or '' if off-topic)."""
    cleaned = _clean_page_for_sentences(text)
    if not cleaned:
        return ""

    terms = extract_core_terms(statement.text)
    nums = [n.lower() for n in statement.numbers_or_dates]
    sentences = re.split(r"(?<=[.!?])\s+", cleaned)

    best_sent = ""
    best_score = 0
    for sent in sentences:
        if len(sent) < 28 or len(sent) > 340:
            continue
        low = sent.lower()
        term_hits = sum(1 for t in terms if re.search(rf"\b{re.escape(t)}\b", low))
        num_hits = sum(1 for n in nums if n in low)
        score = term_hits * 3 + num_hits * 4
        if score > best_score:
            best_score = score
            best_sent = sent

    min_score = 3 if len(terms) <= 1 else 6
    if best_score >= min_score and best_sent:
        return best_sent
    return ""


def _extract_date_from_result(item: dict[str, Any], raw_search_date: str | None = None) -> str | None:
    for candidate in (item.get("published_date"), raw_search_date):
        if not candidate:
            continue
        parsed = parse_date(str(candidate))
        if parsed:
            return parsed.isoformat()
        m = re.search(r"(\d{4}-\d{2}-\d{2})", str(candidate))
        if m:
            return m.group(1)
    text = item.get("text") or ""
    m = re.search(r"\b(20\d{2}-\d{2}-\d{2}|19\d{2}-\d{2}-\d{2})\b", text[:1500])
    return m.group(1) if m else None


class TinyFishClient:
    """Async wrapper for TinyFish Search (/v1/search) and Fetch (/v1/fetch)."""

    def __init__(self, api_key: str, base_url: str = "https://agent.tinyfish.ai") -> None:
        if not api_key:
            raise TinyFishError("TINYFISH_API_KEY is missing in .env")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def _headers(self) -> dict[str, str]:
        return {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json",
        }

    async def search(self, query: str, purpose: str) -> list[dict[str, Any]]:
        """Run a free TinyFish web search with timeout resilience."""
        async with httpx.AsyncClient(base_url=self.base_url, headers=self._headers(), timeout=25.0) as client:
            for attempt in range(2):
                try:
                    resp = await client.get("/v1/search", params={"query": query, "purpose": purpose})
                    if resp.status_code >= 400:
                        raise TinyFishError(f"TinyFish Search failed ({resp.status_code}): {resp.text}")
                    return resp.json().get("results", [])
                except httpx.TimeoutException:
                    if attempt == 1:
                        return []
            return []

    async def fetch_urls(self, urls: list[str], purpose: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Batch fetch URLs in resilient micro-batches with single-URL fallback on timeout."""
        clean_urls = [u for u in urls if u.startswith(("http://", "https://"))][:8]
        if not clean_urls:
            return [], []

        all_results: list[dict[str, Any]] = []
        all_errors: list[dict[str, Any]] = []

        async def _post_batch(batch: list[str], timeout_s: float) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
            async with httpx.AsyncClient(base_url=self.base_url, headers=self._headers(), timeout=timeout_s) as client:
                resp = await client.post(
                    "/v1/fetch",
                    json={"urls": batch, "format": "markdown", "purpose": purpose},
                )
                if resp.status_code >= 400:
                    raise TinyFishError(f"TinyFish Fetch failed ({resp.status_code}): {resp.text}")
                data = resp.json()
                return data.get("results", []), data.get("errors", [])

        for i in range(0, len(clean_urls), 4):
            chunk = clean_urls[i : i + 4]
            try:
                res, errs = await _post_batch(chunk, timeout_s=28.0)
                all_results.extend(res)
                all_errors.extend(errs)
            except httpx.HTTPError:
                for single in chunk:
                    try:
                        res, errs = await _post_batch([single], timeout_s=15.0)
                        all_results.extend(res)
                        all_errors.extend(errs)
                    except httpx.HTTPError as exc:
                        all_errors.append({"url": single, "error": f"Fetch timed out: {exc}"})

        return all_results, all_errors

    def _rank_search_hits(self, hits: list[dict[str, Any]], statement: CheckableStatement, limit: int) -> list[dict[str, Any]]:
        """Filter and rank search hits by core subject term hits in title + snippet."""
        terms = extract_core_terms(statement.text)
        scored: list[tuple[int, int, dict[str, Any]]] = []
        for idx, hit in enumerate(hits):
            url = hit.get("url") or ""
            if not url:
                continue
            blob = f"{hit.get('title', '')} {hit.get('snippet', '')} {url}"
            hits_count = _required_term_hits(blob, terms) if terms else 1
            if terms and hits_count == 0:
                continue
            scored.append((hits_count, -idx, hit))
        scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
        return [item[2] for item in scored[:limit]]

    async def build_repeat_ledger(
        self,
        statement: CheckableStatement,
        target_rows: int = 6,
        on_log: ProgressHook | None = None,
    ) -> tuple[list[LedgerRow], dict[str, str]]:
        """Step 02 (Ledger): Search and batch-fetch strictly on-topic repeating coverage."""
        core_terms = extract_core_terms(statement.text)
        normalized_query_terms = ["language" if t == "langauage" else t for t in core_terms[:7]]
        focused_query = " ".join(normalized_query_terms) if len(normalized_query_terms) >= 2 else statement.text
        hits = await self.search(
            query=focused_query,
            purpose=f"Find exact articles and authoritative sources specifically discussing: {statement.text}",
        )
        ranked_hits = self._rank_search_hits(hits, statement, limit=min(max(target_rows, 4), 10))
        urls = [h["url"] for h in ranked_hits]
        date_hints = {h["url"]: h.get("date") for h in ranked_hits}
        if on_log:
            await on_log(f"TinyFish Search matched {len(urls)} on-topic pages (from {len(hits)} raw hits) for {statement.id}")

        fetched, errors = await self.fetch_urls(
            urls,
            purpose=f"Extract exact wording and publication date for claim: {statement.text}",
        )
        if on_log:
            await on_log(f"TinyFish Fetch retrieved {len(fetched)} pages ({len(errors)} errors)")

        page_texts: dict[str, str] = {}
        ledger: list[LedgerRow] = []
        skipped_offtopic = 0
        for idx, item in enumerate(fetched, start=1):
            url = item.get("final_url") or item.get("url") or ""
            text = item.get("text") or ""
            title = item.get("title") or ""
            if not url or not text:
                continue

            relevant, _ = _page_is_relevant(text, title, statement)
            wording = _best_matching_sentence(text, statement) if relevant else ""
            if not relevant or not wording:
                skipped_offtopic += 1
                continue

            page_texts[url] = text
            if item.get("url"):
                page_texts[item["url"]] = text

            pub_date = _extract_date_from_result(item, date_hints.get(item.get("url", "")))
            ledger.append(
                LedgerRow(
                    id=f"{statement.id}-row-{idx}",
                    statement_id=statement.id,
                    publisher=_domain_label(url),
                    published_date=pub_date,
                    exact_wording=wording,
                    url=url,
                )
            )
        if skipped_offtopic and on_log:
            await on_log(f"Filtered out {skipped_offtopic} off-topic page(s) missing core terms {core_terms}")
        return ledger, page_texts

    async def trace_primary_source(
        self,
        statement: CheckableStatement,
        ledger_rows: list[LedgerRow],
        page_texts: dict[str, str],
        on_log: ProgressHook | None = None,
    ) -> TraceSource:
        """Step 03 (Trace): Search and fetch authoritative/earliest primary sources."""
        core_terms = extract_core_terms(statement.text)
        norm_terms = ["language" if t == "langauage" else t for t in core_terms[:5]]
        term_str = " ".join(norm_terms) if norm_terms else statement.text
        query = f"{term_str} primary official source history"
        hits = await self.search(
            query=query,
            purpose=f"Find earliest primary or authoritative reference verifying: {statement.text}",
        )
        ranked_hits = self._rank_search_hits(hits, statement, limit=5)
        candidate_urls = [h["url"] for h in ranked_hits]
        date_hints = {h["url"]: h.get("date") for h in ranked_hits}

        missing_urls = [u for u in candidate_urls if u not in page_texts]
        fetched, _ = await self.fetch_urls(
            missing_urls,
            purpose=f"Read candidate primary source for: {statement.text}",
        )
        fetched_by_url = {item.get("url"): item for item in fetched if item.get("url")}
        for item in fetched:
            if item.get("url") and item.get("text"):
                page_texts[item["url"]] = item["text"]
            if item.get("final_url") and item.get("text"):
                page_texts[item["final_url"]] = item["text"]

        pool: list[tuple[str, str | None, str, str, int]] = []
        seen_urls: set[str] = set()
        for url in candidate_urls:
            text = page_texts.get(url, "")
            if not text:
                continue
            item = fetched_by_url.get(url, {"text": text, "title": ""})
            relevant, score = _page_is_relevant(text, item.get("title") or "", statement)
            quote = _best_matching_sentence(text, statement) if relevant else ""
            if relevant and quote:
                pub_date = _extract_date_from_result(item, date_hints.get(url))
                pool.append((_domain_label(url), pub_date, quote, url, score))
                seen_urls.add(url)

        for row in ledger_rows:
            if row.url in seen_urls:
                continue
            txt = page_texts.get(row.url, row.exact_wording)
            _, score = _page_is_relevant(txt, "", statement)
            pool.append((row.publisher, row.published_date, row.exact_wording, row.url, score))

        if not pool:
            return TraceSource(
                statement_id=statement.id,
                chain_summary="No on-topic primary source candidates found via TinyFish Search.",
                citations=[],
            )

        def sort_key(entry: tuple[str, str | None, str, str, int]) -> tuple[int, int, str]:
            # Prefer authoritative encyclopedic/gov domains when dates tie or are missing, and earliest date first
            d = parse_date(entry[1])
            pub = entry[0]
            auth_boost = 0 if any(k in pub for k in ("gov", "wikipedia", "edu", "org", "mistral", "openai", "python")) else 1
            return (0, auth_boost, d.isoformat()) if d else (1, auth_boost, "9999-12-31")

        pool.sort(key=sort_key)
        primary_pub, primary_date, primary_quote, primary_url, _ = pool[0]
        if on_log:
            await on_log(f"Earliest on-topic source for {statement.id}: {primary_pub} ({primary_date or 'undated'})")

        citations = list(dict.fromkeys([p[3] for p in pool[:6]]))
        return TraceSource(
            statement_id=statement.id,
            primary_publisher=primary_pub,
            primary_date=primary_date,
            primary_quote=primary_quote,
            primary_url=primary_url,
            chain_summary=f"Traced {len(pool)} on-topic TinyFish sources; primary candidate is {primary_pub} ({primary_date or 'date unknown'}).",
            citations=citations,
        )


def parse_json_block(raw: str) -> Any:
    """Parse JSON returned inside markdown fences or plain text."""
    text = raw.strip()
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if fenced:
        text = fenced.group(1).strip()
    return json.loads(text)
