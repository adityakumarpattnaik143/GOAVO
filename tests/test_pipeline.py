"""End-to-end pipeline and SDK import tests."""

from __future__ import annotations

import httpx
import pytest

from backend.config import Settings
from backend.models import CheckableStatement, LedgerRow, TraceSource
from backend.pipeline import run_reality_check


def test_adk_and_genai_imports_resolve() -> None:
    from google.adk.agents import LlmAgent
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService
    from google.genai import types
    from langfuse import get_client

    assert LlmAgent is not None
    assert Runner is not None
    assert InMemorySessionService is not None
    assert types is not None
    assert get_client is not None


@pytest.mark.asyncio
async def test_full_6_step_pipeline_with_mocked_externals(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(
        tinyfish_api_key="test-tf",
        tinyfish_base_url="https://agent.tinyfish.ai",
        gemini_api_key="test-gem",
        gemini_model="gemini-3.8-flash",
        langfuse_public_key="",
        langfuse_secret_key="",
        langfuse_host="https://cloud.langfuse.com",
    )

    async def fake_split(_settings: Settings, claim: str) -> list[CheckableStatement]:
        return [
            CheckableStatement(
                id="s1",
                text="Costs fell by 50%",
                entities=["Acme"],
                numbers_or_dates=["50%"],
                key_quote="Costs fell by 50%",
            )
        ]

    async def fake_ledger(self, stmt: CheckableStatement, **kwargs) -> tuple[list[LedgerRow], dict[str, str]]:
        return (
            [
                LedgerRow(
                    id="s1-row-1",
                    statement_id=stmt.id,
                    publisher="News Blog",
                    published_date="2026-11-28",
                    exact_wording="Costs fell by 50%",
                    url="https://example.org/blog",
                )
            ],
            {
                "https://example.org/blog": "Costs fell by 50% in tests.",
            },
        )

    async def fake_trace(
        self, stmt: CheckableStatement, rows: list[LedgerRow], page_texts: dict[str, str], **kwargs
    ) -> TraceSource:
        page_texts["https://example.org/primary"] = "Costs fell by 47.3% on batch jobs."
        return TraceSource(
            statement_id=stmt.id,
            primary_publisher="Acme Primary",
            primary_date="2026-11-25",
            primary_quote="Costs fell by 47.3% on batch jobs",
            primary_url="https://example.org/primary",
            chain_summary="Traced to Acme Primary",
            citations=["https://example.org/primary"],
            research_run_id="res-1",
        )

    async def fake_adk_agent(_settings: Settings, agent_name: str, instruction: str, prompt: str) -> str:
        if agent_name == "verdict_judge_agent":
            return (
                '{"verdict": "ROUNDED", "confidence": 0.91, '
                '"summary": "Rounded 47.3% to 50%", '
                '"diff_notes": ["47.3% -> 50%"], '
                '"timeline_steps": ['
                '{"order": 1, "role": "primary_source", "publisher": "Acme Primary", '
                '"published_date": "2026-11-25", "exact_wording": "Costs fell by 47.3% on batch jobs", '
                '"url": "https://example.org/primary", "shift_flag": "ORIGINAL", "shift_note": "Primary"},'
                '{"order": 2, "role": "repeat_article", "publisher": "News Blog", '
                '"published_date": "2026-11-28", "exact_wording": "Costs fell by 50%", '
                '"url": "https://example.org/blog", "shift_flag": "ROUNDED", "shift_note": "Rounded up"}'
                "]}"
            )
        raise AssertionError(f"Unexpected agent {agent_name}")

    def handler(request: httpx.Request) -> httpx.Response:
        if "primary" in str(request.url):
            return httpx.Response(200, text="<html><body>Costs fell by 47.3% on batch jobs.</body></html>")
        return httpx.Response(200, text="<html><body>Costs fell by 50% in tests.</body></html>")

    real_async_client = httpx.AsyncClient

    def mocked_client(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        return real_async_client(*args, **kwargs)

    monkeypatch.setattr("backend.pipeline.split_claim_with_adk", fake_split)
    monkeypatch.setattr("backend.tinyfish_client.TinyFishClient.build_repeat_ledger", fake_ledger)
    monkeypatch.setattr("backend.tinyfish_client.TinyFishClient.trace_primary_source", fake_trace)
    monkeypatch.setattr("backend.adk_agents._run_adk_agent", fake_adk_agent)
    monkeypatch.setattr("backend.verifier.httpx.AsyncClient", mocked_client)

    events: list[dict] = []

    async def emit(evt: dict) -> None:
        events.append(evt)

    report = await run_reality_check("Costs fell by 50%", settings, emit=emit)
    assert report.mode == "live"
    assert len(report.verdicts) == 1
    assert report.verdicts[0].verdict == "ROUNDED"
    assert len(report.verdicts[0].timeline_steps) == 2
    assert len(report.trace_events) >= 6
    assert any(e.get("type") == "report" for e in events)


@pytest.mark.asyncio
async def test_tinyfish_only_mode_without_gemini_key(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(
        tinyfish_api_key="test-tf",
        tinyfish_base_url="https://agent.tinyfish.ai",
        gemini_api_key="",
        gemini_model="gemini-3.8-flash",
        langfuse_public_key="",
        langfuse_secret_key="",
        langfuse_host="https://cloud.langfuse.com",
    )

    async def fake_ledger(self, stmt: CheckableStatement, **kwargs) -> tuple[list[LedgerRow], dict[str, str]]:
        return (
            [
                LedgerRow(
                    id="s1-row-1",
                    statement_id=stmt.id,
                    publisher="news.example",
                    published_date="2026-12-03",
                    exact_wording="Mistral Vibe is an open-source coding agent for your terminal.",
                    url="https://example.org/news",
                )
            ],
            {"https://example.org/news": "Mistral Vibe is an open-source coding agent for your terminal."},
        )

    async def fake_trace(
        self, stmt: CheckableStatement, rows: list[LedgerRow], page_texts: dict[str, str], **kwargs
    ) -> TraceSource:
        page_texts["https://example.org/github"] = "Mistral Vibe is an open-source coding agent for your terminal."
        return TraceSource(
            statement_id=stmt.id,
            primary_publisher="github.com",
            primary_date="2026-12-01",
            primary_quote="Mistral Vibe is an open-source coding agent for your terminal.",
            primary_url="https://example.org/github",
            chain_summary="Traced to github.com",
            citations=["https://example.org/github"],
        )

    monkeypatch.setattr("backend.tinyfish_client.TinyFishClient.build_repeat_ledger", fake_ledger)
    monkeypatch.setattr("backend.tinyfish_client.TinyFishClient.trace_primary_source", fake_trace)

    report = await run_reality_check("Mistral Vibe is an open-source coding agent for your terminal.", settings)
    assert report.mode == "live"
    assert len(report.verdicts) == 1
    assert report.verdicts[0].verdict == "MATCHES"
    assert len(report.verdicts[0].timeline_steps) == 2
