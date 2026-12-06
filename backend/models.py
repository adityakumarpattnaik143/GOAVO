"""Pydantic schemas for the 6-step Reality Check Engine pipeline."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from pydantic import BaseModel, Field


VerdictLabel = Literal[
    "MATCHES",
    "ROUNDED",
    "CHANGED",
    "MISQUOTED",
    "NO_SOURCE_FOUND",
]


class CheckableStatement(BaseModel):
    """Atomic checkable statement extracted in Step 01 (Split)."""

    id: str
    text: str
    entities: list[str] = Field(default_factory=list)
    numbers_or_dates: list[str] = Field(default_factory=list)
    key_quote: str = ""


class LedgerRow(BaseModel):
    """Single repeat-ledger row produced by Step 02 (TinySet)."""

    id: str
    statement_id: str
    publisher: str
    published_date: str | None = None
    exact_wording: str
    url: str
    source_kind: Literal["repeat", "primary_candidate"] = "repeat"
    notes: str | None = None


class TraceSource(BaseModel):
    """Primary-source brief produced by Step 03 (TinyResearch)."""

    statement_id: str
    primary_publisher: str | None = None
    primary_date: str | None = None
    primary_quote: str | None = None
    primary_url: str | None = None
    chain_summary: str = ""
    citations: list[str] = Field(default_factory=list)
    research_run_id: str | None = None


class VerificationResult(BaseModel):
    """Deterministic Python verification output from Step 04 (Verify)."""

    row_id: str
    statement_id: str
    publisher: str
    published_date: str | None = None
    exact_wording: str
    url: str
    is_primary: bool = False
    link_live: bool
    http_status: int | None = None
    quote_matched_exact: bool
    date_status: Literal["in_order", "out_of_order", "unknown"] = "unknown"
    date_in_order: bool = True
    kept: bool = False
    failure_reason: str | None = None


class TimelineStep(BaseModel):
    """Chronological hop shown in the Step 06 Timeline UI."""

    order: int
    role: Literal["primary_source", "repeat_article"]
    publisher: str
    published_date: str | None = None
    exact_wording: str
    url: str
    shift_flag: Literal["ORIGINAL", "MATCHES", "ROUNDED", "CHANGED", "MISQUOTED"] = "MATCHES"
    shift_note: str | None = None


class StatementVerdict(BaseModel):
    """Final Step 05 (Verdict) ruling for one checkable statement."""

    statement_id: str
    statement: str
    verdict: VerdictLabel
    confidence: float = Field(ge=0.0, le=1.0, default=0.8)
    summary: str
    diff_notes: list[str] = Field(default_factory=list)
    primary_source: TraceSource | None = None
    timeline_steps: list[TimelineStep] = Field(default_factory=list)
    dropped_failures: list[VerificationResult] = Field(default_factory=list)


class TraceSpanEvent(BaseModel):
    """Observability span captured for Langfuse & Timeline UI inspection."""

    span_id: str
    step: str
    kind: Literal["model", "tool", "python", "pipeline", "agent", "retriever", "guardrail", "evaluator", "chain"]
    name: str
    status: Literal["ok", "error", "skipped"] = "ok"
    duration_ms: float = 0.0
    input_data: Any = None
    output_data: Any = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class RealityCheckReport(BaseModel):
    """Complete output of a 6-step Reality Check Engine run."""

    run_id: str
    claim: str
    mode: Literal["live", "demo"] = "live"
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    statements: list[CheckableStatement] = Field(default_factory=list)
    ledger_rows: list[LedgerRow] = Field(default_factory=list)
    traces: list[TraceSource] = Field(default_factory=list)
    verifications: list[VerificationResult] = Field(default_factory=list)
    verdicts: list[StatementVerdict] = Field(default_factory=list)
    trace_events: list[TraceSpanEvent] = Field(default_factory=list)
    langfuse_trace_id: str | None = None
    langfuse_trace_url: str | None = None
    langfuse_enabled: bool = False
