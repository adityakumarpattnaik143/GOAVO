"""Sample claim and demo report so users can preview the Timeline UI without GEMINI_API_KEY."""

from __future__ import annotations

import uuid
from backend.models import (
    CheckableStatement,
    LedgerRow,
    RealityCheckReport,
    StatementVerdict,
    TimelineStep,
    TraceSource,
    TraceSpanEvent,
    VerificationResult,
)


SAMPLE_CLAIM = (
    'Tech headlines claimed: "OpenAI\'s new benchmark model cut inference costs by 50% '
    'across every task and eliminated hallucinations."'
)


def build_demo_report(claim: str | None = None) -> RealityCheckReport:
    """Build a deterministic 6-step Reality Check report illustrating ROUNDED & MISQUOTED flags."""
    active_claim = (claim or "").strip() or SAMPLE_CLAIM
    run_id = f"demo-{uuid.uuid4().hex[:8]}"

    s1 = CheckableStatement(
        id="s1",
        text="OpenAI's benchmark cut inference costs by 50% across every task.",
        entities=["OpenAI"],
        numbers_or_dates=["50%"],
        key_quote="cut inference costs by 50% across every task",
    )
    s2 = CheckableStatement(
        id="s2",
        text="The release eliminated hallucinations.",
        entities=["OpenAI"],
        numbers_or_dates=[],
        key_quote="eliminated hallucinations",
    )

    ledger = [
        LedgerRow(
            id="s1-row-1",
            statement_id="s1",
            publisher="Daily Tech Wire",
            published_date="2026-11-28",
            exact_wording="cut inference costs by 50% across every task",
            url="https://example.org/daily-tech-wire/cost-drop",
        ),
        LedgerRow(
            id="s1-row-2",
            statement_id="s1",
            publisher="AI Digest Weekly",
            published_date="2026-11-26",
            exact_wording="reduced batch-cached inference pricing by 47.3% on coding evals",
            url="https://example.org/ai-digest/batch-evals",
        ),
        LedgerRow(
            id="s1-row-3",
            statement_id="s1",
            publisher="Broken Syndicate Mirror",
            published_date="2026-11-20",
            exact_wording="halved all AI compute bills overnight",
            url="https://example.org/404-dead-mirror",
        ),
        LedgerRow(
            id="s2-row-1",
            statement_id="s2",
            publisher="Viral Thread Recap",
            published_date="2026-11-29",
            exact_wording="eliminated hallucinations completely",
            url="https://example.org/viral-recap/no-hallucinations",
        ),
    ]

    t1 = TraceSource(
        statement_id="s1",
        primary_publisher="Official Model Card & Pricing Addendum",
        primary_date="2026-11-25",
        primary_quote="Batch-cached requests showed up to 47.3% lower token cost on long-context coding tasks.",
        primary_url="https://example.org/official/model-card-2026-11-25",
        chain_summary="Traced from Daily Tech Wire (Nov 28) -> AI Digest Weekly (Nov 26) -> Official Model Card (Nov 25).",
        citations=[
            "https://example.org/official/model-card-2026-11-25",
            "https://example.org/ai-digest/batch-evals",
        ],
        research_run_id="demo-research-s1",
    )
    t2 = TraceSource(
        statement_id="s2",
        primary_publisher="Official Model Card & Safety Eval",
        primary_date="2026-11-25",
        primary_quote="Factual error rates declined by 18% on SimpleQA, though unsupported claims still occur.",
        primary_url="https://example.org/official/safety-eval-2026-11-25",
        chain_summary="Traced viral claim back to Official Safety Eval (Nov 25), which explicitly notes hallucinations still occur.",
        citations=["https://example.org/official/safety-eval-2026-11-25"],
        research_run_id="demo-research-s2",
    )

    verifications = [
        VerificationResult(
            row_id="s1-primary",
            statement_id="s1",
            publisher=t1.primary_publisher or "Primary",
            published_date=t1.primary_date,
            exact_wording=t1.primary_quote or "",
            url=t1.primary_url or "",
            is_primary=True,
            link_live=True,
            http_status=200,
            quote_matched_exact=True,
            date_status="in_order",
            date_in_order=True,
            kept=True,
        ),
        VerificationResult(
            row_id="s1-row-2",
            statement_id="s1",
            publisher="AI Digest Weekly",
            published_date="2026-11-26",
            exact_wording="reduced batch-cached inference pricing by 47.3% on coding evals",
            url="https://example.org/ai-digest/batch-evals",
            link_live=True,
            http_status=200,
            quote_matched_exact=True,
            date_status="in_order",
            date_in_order=True,
            kept=True,
        ),
        VerificationResult(
            row_id="s1-row-1",
            statement_id="s1",
            publisher="Daily Tech Wire",
            published_date="2026-11-28",
            exact_wording="cut inference costs by 50% across every task",
            url="https://example.org/daily-tech-wire/cost-drop",
            link_live=True,
            http_status=200,
            quote_matched_exact=True,
            date_status="in_order",
            date_in_order=True,
            kept=True,
        ),
        VerificationResult(
            row_id="s1-row-3",
            statement_id="s1",
            publisher="Broken Syndicate Mirror",
            published_date="2026-11-20",
            exact_wording="halved all AI compute bills overnight",
            url="https://example.org/404-dead-mirror",
            link_live=False,
            http_status=404,
            quote_matched_exact=False,
            date_status="out_of_order",
            date_in_order=False,
            kept=False,
            failure_reason="Link returned HTTP 404; Date 2026-11-20 precedes primary source date 2026-11-25",
        ),
        VerificationResult(
            row_id="s2-primary",
            statement_id="s2",
            publisher=t2.primary_publisher or "Primary",
            published_date=t2.primary_date,
            exact_wording=t2.primary_quote or "",
            url=t2.primary_url or "",
            is_primary=True,
            link_live=True,
            http_status=200,
            quote_matched_exact=True,
            date_status="in_order",
            date_in_order=True,
            kept=True,
        ),
        VerificationResult(
            row_id="s2-row-1",
            statement_id="s2",
            publisher="Viral Thread Recap",
            published_date="2026-11-29",
            exact_wording="eliminated hallucinations completely",
            url="https://example.org/viral-recap/no-hallucinations",
            link_live=True,
            http_status=200,
            quote_matched_exact=True,
            date_status="in_order",
            date_in_order=True,
            kept=True,
        ),
    ]

    verdicts = [
        StatementVerdict(
            statement_id="s1",
            statement=s1.text,
            verdict="ROUNDED",
            confidence=0.92,
            summary="Primary source reported up to 47.3% lower token cost on batch-cached coding tasks; later coverage rounded 47.3% to 50% and broadened scope to 'every task'.",
            diff_notes=[
                "47.3% -> 50% (number rounded up in Nov 28 headline)",
                "Scope shifted from 'batch-cached requests on long-context coding tasks' -> 'across every task'",
            ],
            primary_source=t1,
            timeline_steps=[
                TimelineStep(
                    order=1,
                    role="primary_source",
                    publisher="Official Model Card & Pricing Addendum",
                    published_date="2026-11-25",
                    exact_wording="Batch-cached requests showed up to 47.3% lower token cost on long-context coding tasks.",
                    url="https://example.org/official/model-card-2026-11-25",
                    shift_flag="ORIGINAL",
                    shift_note="Earliest primary source",
                ),
                TimelineStep(
                    order=2,
                    role="repeat_article",
                    publisher="AI Digest Weekly",
                    published_date="2026-11-26",
                    exact_wording="reduced batch-cached inference pricing by 47.3% on coding evals",
                    url="https://example.org/ai-digest/batch-evals",
                    shift_flag="MATCHES",
                    shift_note="Preserves 47.3% and batch-cached coding scope",
                ),
                TimelineStep(
                    order=3,
                    role="repeat_article",
                    publisher="Daily Tech Wire",
                    published_date="2026-11-28",
                    exact_wording="cut inference costs by 50% across every task",
                    url="https://example.org/daily-tech-wire/cost-drop",
                    shift_flag="ROUNDED",
                    shift_note="Rounded 47.3% -> 50% and dropped qualifier",
                ),
            ],
            dropped_failures=[v for v in verifications if v.statement_id == "s1" and not v.kept],
        ),
        StatementVerdict(
            statement_id="s2",
            statement=s2.text,
            verdict="MISQUOTED",
            confidence=0.95,
            summary="Original safety evaluation explicitly stated unsupported claims still occur after an 18% error reduction; viral coverage reversed this into 'eliminated hallucinations'.",
            diff_notes=[
                "'error rates declined by 18%, though unsupported claims still occur' -> 'eliminated hallucinations'",
            ],
            primary_source=t2,
            timeline_steps=[
                TimelineStep(
                    order=1,
                    role="primary_source",
                    publisher="Official Model Card & Safety Eval",
                    published_date="2026-11-25",
                    exact_wording="Factual error rates declined by 18% on SimpleQA, though unsupported claims still occur.",
                    url="https://example.org/official/safety-eval-2026-11-25",
                    shift_flag="ORIGINAL",
                    shift_note="Earliest primary source",
                ),
                TimelineStep(
                    order=2,
                    role="repeat_article",
                    publisher="Viral Thread Recap",
                    published_date="2026-11-29",
                    exact_wording="eliminated hallucinations completely",
                    url="https://example.org/viral-recap/no-hallucinations",
                    shift_flag="MISQUOTED",
                    shift_note="Contradicts primary source caveat",
                ),
            ],
            dropped_failures=[],
        ),
    ]

    spans = [
        TraceSpanEvent(span_id="sp1", step="01 Split", kind="model", name="adk:claim_splitter_agent", duration_ms=420.0, metadata={"statements": 2, "mode": "demo"}),
        TraceSpanEvent(span_id="sp2", step="02 Ledger", kind="tool", name="tinyset:build_repeat_ledger", duration_ms=1180.0, metadata={"rows": 4, "mode": "demo"}),
        TraceSpanEvent(span_id="sp3", step="03 Trace", kind="tool", name="tinyresearch:trace_primary_source", duration_ms=1640.0, metadata={"traces": 2, "mode": "demo"}),
        TraceSpanEvent(span_id="sp4", step="04 Verify", kind="python", name="verifier:plain_python_checks", duration_ms=185.0, metadata={"kept": 5, "dropped": 1}),
        TraceSpanEvent(span_id="sp5", step="05 Verdict", kind="model", name="adk:verdict_judge_agent", duration_ms=510.0, metadata={"verdicts": ["ROUNDED", "MISQUOTED"]}),
        TraceSpanEvent(span_id="sp6", step="06 Show", kind="pipeline", name="timeline:render_report", duration_ms=12.0, metadata={"spans": 6}),
    ]

    return RealityCheckReport(
        run_id=run_id,
        claim=active_claim,
        mode="demo",
        statements=[s1, s2],
        ledger_rows=ledger,
        traces=[t1, t2],
        verifications=verifications,
        verdicts=verdicts,
        trace_events=spans,
        langfuse_trace_id=None,
        langfuse_enabled=False,
    )
