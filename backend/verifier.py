"""Step 04 (Verify): Plain-Python verification of links, word-for-word quotes, and dates."""

from __future__ import annotations

from datetime import date, datetime
import re
from typing import Iterable
from bs4 import BeautifulSoup
import httpx

from backend.models import LedgerRow, TraceSource, VerificationResult


_QUOTE_TRANSLATION = str.maketrans({
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2013": "-",
    "\u2014": "-",
    "\u00a0": " ",
})

_DATE_FORMATS = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%b %d, %Y",
    "%B %d, %Y",
    "%d %b %Y",
    "%d %B %Y",
    "%Y-%m-%dT%H:%M:%SZ",
    "%Y-%m-%dT%H:%M:%S%z",
)


def normalize_text(text: str) -> str:
    """Normalize typography and whitespace for deterministic quote checks."""
    cleaned = text.translate(_QUOTE_TRANSLATION)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def extract_visible_text(html_or_text: str) -> str:
    """Strip HTML tags/scripts/styles into normalized visible text."""
    if "<" not in html_or_text:
        return normalize_text(html_or_text)
    soup = BeautifulSoup(html_or_text, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return normalize_text(soup.get_text(" "))


def quote_exists_word_for_word(page_text: str, quote: str) -> bool:
    """Check whether `quote` appears word-for-word inside `page_text`."""
    norm_quote = normalize_text(quote)
    if len(norm_quote) < 4:
        return False
    norm_page = extract_visible_text(page_text)
    if norm_quote in norm_page:
        return True
    # Fall back to case-insensitive word-boundary match after punctuation normalization.
    return norm_quote.lower() in norm_page.lower()


def parse_date(raw: str | None) -> date | None:
    """Parse common publication date formats into a `datetime.date`."""
    if not raw:
        return None
    candidate = raw.strip()
    if not candidate:
        return None

    iso_prefix = re.match(r"^(\d{4}-\d{2}-\d{2})", candidate)
    if iso_prefix:
        try:
            return date.fromisoformat(iso_prefix.group(1))
        except ValueError:
            pass

    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(candidate, fmt).date()
        except ValueError:
            continue
    return None


def check_date_order(
    candidate_date: str | None,
    primary_date: str | None,
    is_primary: bool,
) -> tuple[str, bool]:
    """Verify chronological consistency between primary source and repeat coverage."""
    parsed_candidate = parse_date(candidate_date)
    parsed_primary = parse_date(primary_date)

    if parsed_candidate is None:
        return "unknown", True
    if is_primary:
        return "in_order", True
    if parsed_primary is None:
        return "in_order", True
    if parsed_candidate >= parsed_primary:
        return "in_order", True
    return "out_of_order", False


async def check_url_and_quote(
    client: httpx.AsyncClient,
    url: str,
    quote: str,
) -> tuple[bool, int | None, bool, str | None]:
    """Fetch a URL directly in Python and verify liveness + exact quote presence."""
    if not url.startswith(("http://", "https://")):
        return False, None, False, "Invalid URL scheme"

    try:
        resp = await client.get(url, follow_redirects=True)
    except httpx.HTTPError as exc:
        return False, None, False, f"HTTP fetch error: {exc.__class__.__name__}"

    if resp.status_code >= 400:
        return False, resp.status_code, False, f"Link returned HTTP {resp.status_code}"

    matched = quote_exists_word_for_word(resp.text, quote)
    if not matched:
        return True, resp.status_code, False, "Quote not found word-for-word on page"
    return True, resp.status_code, True, None


async def verify_statement_sources(
    statement_id: str,
    rows: Iterable[LedgerRow],
    trace: TraceSource | None,
    page_texts: dict[str, str] | None = None,
    timeout_seconds: float = 12.0,
) -> list[VerificationResult]:
    """Run Plain-Python verification across primary source + repeat ledger rows."""
    candidates: list[tuple[str, str, str | None, str, str, bool]] = []

    if trace and trace.primary_url and trace.primary_quote:
        candidates.append((
            f"{statement_id}-primary",
            trace.primary_publisher or "Primary Source",
            trace.primary_date,
            trace.primary_quote,
            trace.primary_url,
            True,
        ))

    seen_urls: set[str] = {trace.primary_url} if (trace and trace.primary_url) else set()
    for row in rows:
        if row.url in seen_urls:
            continue
        seen_urls.add(row.url)
        candidates.append((
            row.id,
            row.publisher,
            row.published_date,
            row.exact_wording,
            row.url,
            row.source_kind == "primary_candidate",
        ))

    primary_date = trace.primary_date if trace else None
    results: list[VerificationResult] = []
    headers = {"User-Agent": "RealityCheckEngine/1.0 (+plain-python-verifier)"}
    cached_texts = page_texts or {}

    async with httpx.AsyncClient(timeout=timeout_seconds, headers=headers) as client:
        for row_id, publisher, pub_date, wording, url, is_primary in candidates:
            if url in cached_texts:
                live = True
                status_code = 200
                quote_ok = quote_exists_word_for_word(cached_texts[url], wording)
                err = None if quote_ok else "Quote not found word-for-word on page"
            else:
                live, status_code, quote_ok, err = await check_url_and_quote(client, url, wording)

            date_status, date_ok = check_date_order(pub_date, primary_date, is_primary)

            reasons: list[str] = []
            if err:
                reasons.append(err)
            if not date_ok:
                reasons.append(f"Date {pub_date} precedes primary source date {primary_date}")

            kept = live and quote_ok and date_ok
            results.append(
                VerificationResult(
                    row_id=row_id,
                    statement_id=statement_id,
                    publisher=publisher,
                    published_date=pub_date,
                    exact_wording=wording,
                    url=url,
                    is_primary=is_primary,
                    link_live=live,
                    http_status=status_code,
                    quote_matched_exact=quote_ok,
                    date_status=date_status,  # type: ignore[arg-type]
                    date_in_order=date_ok,
                    kept=kept,
                    failure_reason="; ".join(reasons) if reasons else None,
                )
            )

    return results
