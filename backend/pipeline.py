"""Simple 6-step Reality Check Engine orchestrator (TinyFish-first)."""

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
) -> RealityCheckReport:
    """Execute the 6-step Reality Check Engine pipeline prioritizing TinyFish Search + Fetch."""
    run_id = uuid.uuid4().hex[:12]
    tracer = RunTracer(settings, run_id=run_id, claim=claim)
    tinyfish = TinyFishClient(settings.tinyfish_api_key, settings.tinyfish_base_url)

    async def log_msg(step: str, message: str) -> None:
        await _emit(emit, {"type": "log", "step": step, "message": message})

    with tracer.span("00 Pipeline", "pipeline", "reality_check_run", {"claim_len": len(claim)}):
        # Step 01: Split
        await _emit(emit, {"type": "step_started", "step": "01 Split"})
        split_name = f"adk:{settings.gemini_model}" if settings.has_gemini else "python:split_claim_simple"
        with tracer.span("01 Split", "model" if settings.has_gemini else "python", split_name) as sp:
            statements = await split_claim_with_adk(settings, claim)
            sp["statement_count"] = len(statements)
        await _emit(emit, {"type": "step_completed", "step": "01 Split", "count": len(statements)})

        # Step 02: Ledger (TinyFish Search + Fetch)
        await _emit(emit, {"type": "step_started", "step": "02 Ledger"})
        all_ledger_rows: list[LedgerRow] = []
        rows_by_stmt: dict[str, list[LedgerRow]] = {}
        page_texts: dict[str, str] = {}
        for stmt in statements:
            with tracer.span("02 Ledger", "tool", "tinyfish:search_and_fetch_ledger", {"statement_id": stmt.id}) as sp:
                rows, texts = await tinyfish.build_repeat_ledger(
                    stmt,
                    target_rows=ledger_target_rows,
                    on_log=lambda m, st="02 Ledger": log_msg(st, m),
                )
                rows_by_stmt[stmt.id] = rows
                all_ledger_rows.extend(rows)
                page_texts.update(texts)
                sp["row_count"] = len(rows)
        await _emit(emit, {"type": "step_completed", "step": "02 Ledger", "count": len(all_ledger_rows)})

        # Step 03: Trace (TinyFish Primary Source Search + Fetch)
        await _emit(emit, {"type": "step_started", "step": "03 Trace"})
        traces: list[TraceSource] = []
        trace_by_stmt: dict[str, TraceSource] = {}
        for stmt in statements:
            with tracer.span("03 Trace", "tool", "tinyfish:trace_primary_source", {"statement_id": stmt.id}) as sp:
                trace = await tinyfish.trace_primary_source(
                    stmt,
                    rows_by_stmt.get(stmt.id, []),
                    page_texts,
                    on_log=lambda m, st="03 Trace": log_msg(st, m),
                )
                trace_by_stmt[stmt.id] = trace
                traces.append(trace)
                sp["citations"] = len(trace.citations)
        await _emit(emit, {"type": "step_completed", "step": "03 Trace", "count": len(traces)})

        # Step 04: Verify (Plain-Python)
        await _emit(emit, {"type": "step_started", "step": "04 Verify"})
        all_verifications: list[VerificationResult] = []
        kept_by_stmt: dict[str, list[VerificationResult]] = {}
        dropped_by_stmt: dict[str, list[VerificationResult]] = {}
        for stmt in statements:
            with tracer.span("04 Verify", "python", "verifier:plain_python", {"statement_id": stmt.id}) as sp:
                checks = await verify_statement_sources(
                    stmt.id,
                    rows_by_stmt.get(stmt.id, []),
                    trace_by_stmt.get(stmt.id),
                    page_texts=page_texts,
                )
                kept = [c for c in checks if c.kept]
                dropped = [c for c in checks if not c.kept]
                kept_by_stmt[stmt.id] = kept
                dropped_by_stmt[stmt.id] = dropped
                all_verifications.extend(checks)
                sp["kept"] = len(kept)
                sp["dropped"] = len(dropped)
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
        verdict_name = f"adk:{settings.gemini_model}" if settings.has_gemini else "python:rule_verdict_simple"
        for stmt in statements:
            with tracer.span(
                "05 Verdict",
                "model" if settings.has_gemini else "python",
                verdict_name,
                {"statement_id": stmt.id},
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
        await _emit(emit, {"type": "step_completed", "step": "05 Verdict", "count": len(verdicts)})

        # Step 06: Show
        await _emit(emit, {"type": "step_started", "step": "06 Show"})
        with tracer.span("06 Show", "pipeline", "timeline:assemble_report"):
            pass
        await _emit(emit, {"type": "step_completed", "step": "06 Show"})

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
        langfuse_enabled=tracer.langfuse_enabled,
    )
    await _emit(emit, {"type": "report", "report": report.model_dump()})
    return report
