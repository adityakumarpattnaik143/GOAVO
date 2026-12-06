"""Simple TinyFish Search + Fetch client (fast, free, TINYFISH_API_KEY only)."""

from __future__ import annotations

import json
import re
from typing import Any, Awaitable, Callable
from urllib.parse import urlparse
import httpx

from backend.models import CheckableStatement, LedgerRow, TraceSource
from backend.verifier import parse_date


ProgressHook = Callable[[str], Awaitable[None]]


class TinyFishError(RuntimeError):
    """Raised when a TinyFish API call fails."""


def _domain_label(url: str) -> str:
    host = urlparse(url).netloc.lower()
    return host.removeprefix("www.") or "Unknown"


def _best_matching_sentence(text: str, statement: CheckableStatement) -> str:
    """Pick the sentence from fetched page markdown that best matches the statement."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return ""

    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    keywords = {
        w.lower()
        for w in re.findall(r"[A-Za-z0-9.%-]{3,}", statement.text)
        if w.lower() not in {"the", "and", "that", "with", "from", "this", "have", "were", "their"}
    }
    nums = {n.lower() for n in statement.numbers_or_dates}

    best_sent = ""
    best_score = -1
    for sent in sentences:
        if len(sent) < 25 or len(sent) > 360:
            continue
        low = sent.lower()
        score = sum(2 for kw in keywords if kw in low) + sum(4 for n in nums if n in low)
        if score > best_score:
            best_score = score
            best_sent = sent

    if best_sent:
        return best_sent
    return cleaned[:260].strip()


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
    m = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", text[:1500])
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
        """Run a free TinyFish web search."""
        async with httpx.AsyncClient(base_url=self.base_url, headers=self._headers(), timeout=20.0) as client:
            resp = await client.get("/v1/search", params={"query": query, "purpose": purpose})
            if resp.status_code >= 400:
                raise TinyFishError(f"TinyFish Search failed ({resp.status_code}): {resp.text}")
            return resp.json().get("results", [])

    async def fetch_urls(self, urls: list[str], purpose: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Batch fetch up to 10 URLs with TinyFish Fetch."""
        clean_urls = [u for u in urls if u.startswith(("http://", "https://"))][:10]
        if not clean_urls:
            return [], []
        async with httpx.AsyncClient(base_url=self.base_url, headers=self._headers(), timeout=60.0) as client:
            resp = await client.post(
                "/v1/fetch",
                json={"urls": clean_urls, "format": "markdown", "purpose": purpose},
            )
            if resp.status_code >= 400:
                raise TinyFishError(f"TinyFish Fetch failed ({resp.status_code}): {resp.text}")
            data = resp.json()
            return data.get("results", []), data.get("errors", [])

    async def build_repeat_ledger(
        self,
        statement: CheckableStatement,
        target_rows: int = 6,
        on_log: ProgressHook | None = None,
    ) -> tuple[list[LedgerRow], dict[str, str]]:
        """Step 02 (Ledger): Search and batch-fetch repeating coverage via TinyFish."""
        hits = await self.search(
            query=statement.text,
            purpose="Find articles and pages repeating or reporting this factual claim",
        )
        urls = [h["url"] for h in hits if h.get("url")][: min(target_rows, 10)]
        date_hints = {h["url"]: h.get("date") for h in hits if h.get("url")}
        if on_log:
            await on_log(f"TinyFish Search found {len(urls)} candidate pages for {statement.id}")

        fetched, errors = await self.fetch_urls(
            urls,
            purpose="Extract exact wording and publication date for repeat ledger",
        )
        if on_log:
            await on_log(f"TinyFish Fetch retrieved {len(fetched)} pages ({len(errors)} errors)")

        page_texts: dict[str, str] = {}
        ledger: list[LedgerRow] = []
        for idx, item in enumerate(fetched, start=1):
            url = item.get("final_url") or item.get("url") or ""
            text = item.get("text") or ""
            if not url or not text:
                continue
            page_texts[url] = text
            if item.get("url"):
                page_texts[item["url"]] = text

            wording = _best_matching_sentence(text, statement)
            if not wording:
                continue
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
        return ledger, page_texts

    async def trace_primary_source(
        self,
        statement: CheckableStatement,
        ledger_rows: list[LedgerRow],
        page_texts: dict[str, str],
        on_log: ProgressHook | None = None,
    ) -> TraceSource:
        """Step 03 (Trace): Search and fetch candidate primary sources via TinyFish."""
        entity_hint = " ".join(statement.entities[:2])
        query = f"{entity_hint} {statement.text} official announcement OR paper OR report".strip()
        hits = await self.search(
            query=query,
            purpose="Trace claim back to the earliest original or official primary source",
        )
        candidate_urls = [h["url"] for h in hits if h.get("url")][:5]
        date_hints = {h["url"]: h.get("date") for h in hits if h.get("url")}

        missing_urls = [u for u in candidate_urls if u not in page_texts]
        fetched, _ = await self.fetch_urls(
            missing_urls,
            purpose="Read candidate primary source to extract original wording and date",
        )
        fetched_by_url = {item.get("url"): item for item in fetched if item.get("url")}
        for item in fetched:
            if item.get("url") and item.get("text"):
                page_texts[item["url"]] = item["text"]
            if item.get("final_url") and item.get("text"):
                page_texts[item["final_url"]] = item["text"]

        # Combine fetched primary hits + existing ledger rows and pick earliest dated source.
        pool: list[tuple[str, str | None, str, str]] = []
        for url in candidate_urls:
            text = page_texts.get(url, "")
            if not text:
                continue
            item = fetched_by_url.get(url, {"text": text})
            pub_date = _extract_date_from_result(item, date_hints.get(url))
            quote = _best_matching_sentence(text, statement)
            if quote:
                pool.append((_domain_label(url), pub_date, quote, url))

        for row in ledger_rows:
            pool.append((row.publisher, row.published_date, row.exact_wording, row.url))

        if not pool:
            return TraceSource(
                statement_id=statement.id,
                chain_summary="No primary source candidates found via TinyFish Search.",
                citations=[],
            )

        def sort_key(entry: tuple[str, str | None, str, str]) -> tuple[int, str]:
            d = parse_date(entry[1])
            return (0, d.isoformat()) if d else (1, "9999-12-31")

        pool.sort(key=sort_key)
        primary_pub, primary_date, primary_quote, primary_url = pool[0]
        if on_log:
            await on_log(f"Earliest source candidate for {statement.id}: {primary_pub} ({primary_date or 'undated'})")

        citations = list(dict.fromkeys([p[3] for p in pool[:6]]))
        return TraceSource(
            statement_id=statement.id,
            primary_publisher=primary_pub,
            primary_date=primary_date,
            primary_quote=primary_quote,
            primary_url=primary_url,
            chain_summary=f"Traced {len(pool)} TinyFish sources; earliest dated candidate is {primary_pub} ({primary_date or 'date unknown'}).",
            citations=citations,
        )


def parse_json_block(raw: str) -> Any:
    """Parse JSON returned inside markdown fences or plain text."""
    text = raw.strip()
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if fenced:
        text = fenced.group(1).strip()
    return json.loads(text)
