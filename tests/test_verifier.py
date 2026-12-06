"""Tests for Step 04 Plain-Python verification (quotes, links, dates)."""

from __future__ import annotations

import httpx
import pytest

from backend.models import LedgerRow, TraceSource
from backend.verifier import (
    check_claim_relevance,
    check_date_order,
    check_url_and_quote,
    extract_core_terms,
    quote_exists_word_for_word,
    verify_statement_sources,
)


def test_quote_exists_word_for_word_normalizes_curly_quotes_and_html() -> None:
    html = """
    <html><head><style>.x{}</style></head>
    <body>
      <article>
        <p>Batch-cached requests showed up to 47.3% lower token cost on long\u2013context coding tasks.</p>
      </article>
      <script>console.log("ignore")</script>
    </body></html>
    """
    assert quote_exists_word_for_word(
        html,
        "Batch-cached requests showed up to 47.3% lower token cost on long-context coding tasks.",
    )
    assert not quote_exists_word_for_word(html, "cut inference costs by 50% across every task")


def test_check_date_order() -> None:
    assert check_date_order("2026-11-28", "2026-11-25", is_primary=False) == ("in_order", True)
    assert check_date_order("2026-11-20", "2026-11-25", is_primary=False) == ("out_of_order", False)
    assert check_date_order("2026-11-25", "2026-11-25", is_primary=True) == ("in_order", True)
    assert check_date_order(None, "2026-11-25", is_primary=False) == ("unknown", True)


@pytest.mark.asyncio
async def test_check_url_and_quote_with_mock_transport() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == "https://example.org/live":
            return httpx.Response(200, text="<p>Exact quote appears here in full.</p>")
        if str(request.url) == "https://example.org/missing":
            return httpx.Response(404, text="Not Found")
        return httpx.Response(200, text="<p>Different text altogether.</p>")

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        live, code, quote_ok, err = await check_url_and_quote(
            client, "https://example.org/live", "Exact quote appears here in full."
        )
        assert live is True
        assert code == 200
        assert quote_ok is True
        assert err is None

        live2, code2, quote_ok2, err2 = await check_url_and_quote(
            client, "https://example.org/missing", "Exact quote"
        )
        assert live2 is False
        assert code2 == 404
        assert quote_ok2 is False
        assert "404" in (err2 or "")

        live3, code3, quote_ok3, err3 = await check_url_and_quote(
            client, "https://example.org/mismatch", "Exact quote appears here in full."
        )
        assert live3 is True
        assert code3 == 200
        assert quote_ok3 is False
        assert "word-for-word" in (err3 or "")


@pytest.mark.asyncio
async def test_verify_statement_sources_drops_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "primary" in str(request.url):
            return httpx.Response(200, text="<p>Up to 47.3% lower token cost.</p>")
        if "repeat-ok" in str(request.url):
            return httpx.Response(200, text="<p>Costs fell 50% across tasks.</p>")
        return httpx.Response(404, text="Gone")

    real_async_client = httpx.AsyncClient

    def mocked_client(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        return real_async_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", mocked_client)

    trace = TraceSource(
        statement_id="s1",
        primary_publisher="Primary",
        primary_date="2026-11-25",
        primary_quote="Up to 47.3% lower token cost.",
        primary_url="https://example.org/primary",
    )
    rows = [
        LedgerRow(
            id="r1",
            statement_id="s1",
            publisher="Repeat OK",
            published_date="2026-11-27",
            exact_wording="Costs fell 50% across tasks.",
            url="https://example.org/repeat-ok",
        ),
        LedgerRow(
            id="r2",
            statement_id="s1",
            publisher="Dead Link",
            published_date="2026-11-20",
            exact_wording="Costs fell 50%.",
            url="https://example.org/dead",
        ),
    ]

    results = await verify_statement_sources("s1", rows, trace)
    kept = [r for r in results if r.kept]
    dropped = [r for r in results if not r.kept]

    assert len(kept) == 2
    assert len(dropped) == 1
    assert dropped[0].publisher == "Dead Link"
    assert dropped[0].date_in_order is False
    assert dropped[0].link_live is False


def test_relevance_filter_rejects_offtopic_hyderabad_page() -> None:
    terms = extract_core_terms("brahmapur is just renamed from berhampur")
    assert "brahmapur" in terms
    assert "berhampur" in terms

    hyderabad_page = "<p>Hyderabad civic body renamed three junctions in Telangana yesterday.</p>"
    ok, reason = check_claim_relevance(hyderabad_page, "brahmapur is just renamed from berhampur")
    assert ok is False
    assert "Off-topic" in (reason or "")

    odisha_page = "<p>Berhampur in Ganjam district of Odisha is also spelled Brahmapur.</p>"
    ok2, reason2 = check_claim_relevance(odisha_page, "brahmapur is just renamed from berhampur")
    assert ok2 is True
    assert reason2 is None
