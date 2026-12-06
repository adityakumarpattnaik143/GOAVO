"""Simple 6-step Reality Check Engine orchestrator (TinyFish-first + Langfuse v5 telemetry)."""

from __future__ import annotations

import uuid
from typing import Any, Awaitable, Callable

from backend.adk_agents import rule_verdict_with_adk, split_claim_with_adk
from backend.config import Settings
from backend.models import (
    LedgerRow,
    RealityCheckReport,
    StatementVerdict,
    TraceSource,
    VerificationResult,
)
from backend.observability import RunTracer
from backend.tinyfish_client import TinyFishClient
from backend.verifier import verify_statement_sources


EventEmitter = Callable[[dict[str, Any]], Awaitable[None]]


async def _emit(emitter: EventEmitter | None, event: dict[str, Any]) -> None:
    if emitter is not None:
        await emitter(event)


async def run_reality_check(
    claim: str,
    settings: Settings,
    ledger_target_rows: int = 6,
    emit: EventEmitter | None = None,
    user_label: str | None = None,
) -> RealityCheckReport:
    """Execute the 6-step Reality Check Engine pipeline with full Langfuse span telemetry."""
    run_id = uuid.uuid4().hex[:12]
    tracer = RunTracer(settings, run_id=run_id, claim=claim, user_id=user_label)
    tinyfish = TinyFishClient(settings.tinyfish_api_key, settings.tinyfish_base_url)

    async def log_msg(step: str, message: str) -> None:
        await _emit(emit, {"type": "log", "step": step, "message": message})

    with tracer.span("00 Pipeline", "chain", "reality_check_run", {"claim_len": len(claim)}, input_data={"claim": claim, "target_rows": ledger_target_rows}) as root_sp:
        # Step 01: Split
        await _emit(emit, {"type": "step_started", "step": "01 Split"})
        split_kind = "model" if settings.has_gemini else "agent"
        split_name = f"adk:{settings.gemini_model}" if settings.has_gemini else "python:split_claim_simple"
        with tracer.span("01 Split", split_kind, split_name, input_data={"claim": claim}) as sp:
            statements = await split_claim_with_adk(settings, claim)
            sp["statement_count"] = len(statements)
            sp["output"] = [s.model_dump() for s in statements]
        await _emit(emit, {"type": "step_completed", "step": "01 Split", "count": len(statements)})

        # Step 02: Ledger (TinyFish Search + Fetch)
        await _emit(emit, {"type": "step_started", "step": "02 Ledger"})
        all_ledger_rows: list[LedgerRow] = []
        rows_by_stmt: dict[str, list[LedgerRow]] = {}
        page_texts: dict[str, str] = {}
        for stmt in statements:
            with tracer.span(
                "02 Ledger",
                "retriever",
                "tinyfish:search_and_fetch_ledger",
                {"statement_id": stmt.id},
                input_data={"statement": stmt.text, "target_rows": ledger_target_rows},
            ) as sp:
                rows, texts = await tinyfish.build_repeat_ledger(
                    stmt,
                    target_rows=ledger_target_rows,
                    on_log=lambda m, st="02 Ledger": log_msg(st, m),
                )
                rows_by_stmt[stmt.id] = rows
                all_ledger_rows.extend(rows)
                page_texts.update(texts)
                sp["row_count"] = len(rows)
                sp["output"] = [{"publisher": r.publisher, "date": r.published_date, "url": r.url} for r in rows]
        await _emit(emit, {"type": "step_completed", "step": "02 Ledger", "count": len(all_ledger_rows)})

        # Step 03: Trace (TinyFish Primary Source Search + Fetch)
        await _emit(emit, {"type": "step_started", "step": "03 Trace"})
        traces: list[TraceSource] = []
        trace_by_stmt: dict[str, TraceSource] = {}
        for stmt in statements:
            with tracer.span(
                "03 Trace",
                "tool",
                "tinyfish:trace_primary_source",
                {"statement_id": stmt.id},
                input_data={"statement": stmt.text, "ledger_count": len(rows_by_stmt.get(stmt.id, []))},
            ) as sp:
                trace = await tinyfish.trace_primary_source(
                    stmt,
                    rows_by_stmt.get(stmt.id, []),
                    page_texts,
                    on_log=lambda m, st="03 Trace": log_msg(st, m),
                )
                trace_by_stmt[stmt.id] = trace
                traces.append(trace)
                sp["citations"] = len(trace.citations)
                sp["output"] = {
                    "primary_publisher": trace.primary_publisher,
                    "primary_date": trace.primary_date,
                    "primary_url": trace.primary_url,
                }
        await _emit(emit, {"type": "step_completed", "step": "03 Trace", "count": len(traces)})

        # Step 04: Verify (Plain-Python Guardrail)
        await _emit(emit, {"type": "step_started", "step": "04 Verify"})
        all_verifications: list[VerificationResult] = []
        kept_by_stmt: dict[str, list[VerificationResult]] = {}
        dropped_by_stmt: dict[str, list[VerificationResult]] = {}
        for stmt in statements:
            with tracer.span(
                "04 Verify",
                "guardrail",
                "verifier:plain_python",
                {"statement_id": stmt.id},
                input_data={"statement": stmt.text, "candidates": len(rows_by_stmt.get(stmt.id, []))},
            ) as sp:
                checks = await verify_statement_sources(
                    stmt.id,
                    rows_by_stmt.get(stmt.id, []),
                    trace_by_stmt.get(stmt.id),
                    page_texts=page_texts,
                    claim_text=stmt.text,
                )
                kept = [c for c in checks if c.kept]
                dropped = [c for c in checks if not c.kept]
                kept_by_stmt[stmt.id] = kept
                dropped_by_stmt[stmt.id] = dropped
                all_verifications.extend(checks)
                sp["kept"] = len(kept)
                sp["dropped"] = len(dropped)
                sp["output"] = {
                    "kept_urls": [k.url for k in kept],
                    "dropped_reasons": [d.failure_reason for d in dropped],
                }
        await _emit(
            emit,
            {
                "type": "step_completed",
                "step": "04 Verify",
                "kept": sum(len(v) for v in kept_by_stmt.values()),
                "dropped": sum(len(v) for v in dropped_by_stmt.values()),
            },
        )

        # Step 05: Verdict
        await _emit(emit, {"type": "step_started", "step": "05 Verdict"})
        verdicts: list[StatementVerdict] = []
        verdict_kind = "model" if settings.has_gemini else "evaluator"
        verdict_name = f"adk:{settings.gemini_model}" if settings.has_gemini else "python:rule_verdict_simple"
        for stmt in statements:
            with tracer.span(
                "05 Verdict",
                verdict_kind,
                verdict_name,
                {"statement_id": stmt.id},
                input_data={"statement": stmt.text, "verified_count": len(kept_by_stmt.get(stmt.id, []))},
            ) as sp:
                verdict = await rule_verdict_with_adk(
                    settings,
                    stmt,
                    trace_by_stmt.get(stmt.id),
                    kept_by_stmt.get(stmt.id, []),
                    dropped_by_stmt.get(stmt.id, []),
                )
                verdicts.append(verdict)
                sp["verdict"] = verdict.verdict
                sp["output"] = {"verdict": verdict.verdict, "confidence": verdict.confidence, "summary": verdict.summary}
        await _emit(emit, {"type": "step_completed", "step": "05 Verdict", "count": len(verdicts)})

        # Step 06: Show
        await _emit(emit, {"type": "step_started", "step": "06 Show"})
        with tracer.span("06 Show", "pipeline", "timeline:assemble_report") as sp:
            sp["output"] = {"verdicts": [v.verdict for v in verdicts]}
        await _emit(emit, {"type": "step_completed", "step": "06 Show"})

        root_sp["output"] = {
            "primary_verdict": verdicts[0].verdict if verdicts else "NO_SOURCE_FOUND",
            "verified_hops": sum(len(v.timeline_steps) for v in verdicts),
            "dropped_failures": sum(len(v.dropped_failures) for v in verdicts),
        }

    if verdicts:
        tracer.record_scores(
            verdict=verdicts[0].verdict,
            confidence=verdicts[0].confidence,
            verified_hops=sum(len(v.timeline_steps) for v in verdicts),
            dropped_failures=sum(len(v.dropped_failures) for v in verdicts),
        )
    tracer.flush()

    report = RealityCheckReport(
        run_id=run_id,
        claim=claim,
        mode="live",
        statements=statements,
        ledger_rows=all_ledger_rows,
        traces=traces,
        verifications=all_verifications,
        verdicts=verdicts,
        trace_events=tracer.spans,
        langfuse_trace_id=tracer.langfuse_trace_id,
        langfuse_trace_url=tracer.langfuse_trace_url,
        langfuse_enabled=tracer.langfuse_enabled,
    )
    await _emit(emit, {"type": "report", "report": report.model_dump()})
    return report
