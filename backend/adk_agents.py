"""Simple claim splitting and verdict ruling (TinyFish-first, optional Gemini ADK)."""

from __future__ import annotations

import json
import re
import uuid
from typing import Any
from pydantic import BaseModel, Field

from backend.config import Settings
from backend.models import (
    CheckableStatement,
    StatementVerdict,
    TimelineStep,
    TraceSource,
    VerdictLabel,
    VerificationResult,
)
from backend.tinyfish_client import parse_json_block
from backend.verifier import extract_core_terms, normalize_text, parse_date


class MissingCredentialsError(RuntimeError):
    """Raised only when an explicit ADK call lacks GEMINI_API_KEY."""


class _SplitOutput(BaseModel):
    statements: list[CheckableStatement] = Field(default_factory=list)


class _TimelineDraft(BaseModel):
    order: int
    role: str
    publisher: str
    published_date: str | None = None
    exact_wording: str
    url: str
    shift_flag: str
    shift_note: str | None = None


class _VerdictOutput(BaseModel):
    verdict: VerdictLabel
    confidence: float = 0.85
    summary: str
    diff_notes: list[str] = Field(default_factory=list)
    timeline_steps: list[_TimelineDraft] = Field(default_factory=list)


_NEGATION_WORDS = {"not", "never", "no", "none", "eliminated", "zero", "impossible", "still", "occur", "remains"}


def _extract_numbers(text: str) -> list[str]:
    return re.findall(r"\d+(?:\.\d+)?%?", text)


def _extract_entities(text: str) -> list[str]:
    capitalized = re.findall(r"\b[A-Z][A-Za-z0-9.-]{1,25}\b", text)
    skip = {"The", "This", "That", "In", "On", "At", "Tech", "According"}
    caps = [w for w in capitalized if w not in skip]
    if caps:
        return list(dict.fromkeys(caps))[:4]
    return extract_core_terms(text)[:4]


def split_claim_simple(claim: str) -> list[CheckableStatement]:
    """Step 01 (Split): Simple deterministic claim splitter requiring no external LLM key."""
    cleaned = re.sub(r"\s+", " ", claim).strip()
    raw_parts = re.split(r"(?<=[.!?])\s+|;\s+", cleaned)
    parts: list[str] = []
    for p in raw_parts:
        p = p.strip(" \"'")
        if len(p) >= 8:
            parts.append(p)
    if not parts:
        parts = [cleaned]

    statements: list[CheckableStatement] = []
    for idx, part in enumerate(parts[:4], start=1):
        statements.append(
            CheckableStatement(
                id=f"s{idx}",
                text=part,
                entities=_extract_entities(part),
                numbers_or_dates=_extract_numbers(part),
                key_quote=part[:180],
            )
        )
    return statements


def _compare_texts(primary_text: str, candidate_text: str) -> tuple[str, str | None]:
    """Classify wording shift between primary quote and repeating quote."""
    p_norm = normalize_text(primary_text).lower()
    c_norm = normalize_text(candidate_text).lower()
    if p_norm == c_norm or p_norm in c_norm or c_norm in p_norm:
        return "MATCHES", "Matches primary source wording"

    p_nums = _extract_numbers(p_norm)
    c_nums = _extract_numbers(c_norm)
    if p_nums and c_nums and p_nums != c_nums:
        try:
            p_val = float(p_nums[0].rstrip("%"))
            c_val = float(c_nums[0].rstrip("%"))
            if p_val and abs(p_val - c_val) / max(p_val, 1.0) <= 0.15:
                return "ROUNDED", f"Number shifted from {p_nums[0]} to {c_nums[0]}"
        except ValueError:
            pass
        return "CHANGED", f"Numbers differ ({p_nums[0]} vs {c_nums[0]})"

    p_neg = {w for w in re.findall(r"[a-z]+", p_norm) if w in _NEGATION_WORDS}
    c_neg = {w for w in re.findall(r"[a-z]+", c_norm) if w in _NEGATION_WORDS}
    if ("eliminated" in c_neg or "never" in c_neg) and ("still" in p_neg or "occur" in p_neg):
        return "MISQUOTED", "Negation/qualifier reversed relative to primary source"

    p_words = set(extract_core_terms(p_norm))
    c_words = set(extract_core_terms(c_norm))
    denom = max(min(len(p_words), len(c_words)), 1)
    overlap = len(p_words & c_words) / denom
    if overlap >= 0.35:
        return "MATCHES", "Consistent with primary source facts"
    if overlap >= 0.15:
        return "CHANGED", "Partially reworded compared to primary source"
    return "CHANGED", "Different framing or details compared to primary source"


def rule_verdict_simple(
    statement: CheckableStatement,
    trace: TraceSource | None,
    verified_rows: list[VerificationResult],
    dropped_rows: list[VerificationResult],
) -> StatementVerdict:
    """Step 05 (Verdict): Deterministic verdict and timeline builder (no Gemini key required)."""
    if not verified_rows:
        return StatementVerdict(
            statement_id=statement.id,
            statement=statement.text,
            verdict="NO_SOURCE_FOUND",
            confidence=0.9,
            summary="No live, word-for-word verified source survived Plain-Python verification.",
            diff_notes=[r.failure_reason or "Failed verification" for r in dropped_rows],
            primary_source=trace,
            timeline_steps=[],
            dropped_failures=dropped_rows,
        )

    ordered = sorted(
        verified_rows,
        key=lambda r: (0 if r.is_primary else 1, parse_date(r.published_date).isoformat() if parse_date(r.published_date) else "9999-12-31"),
    )
    primary = ordered[0]
    timeline_steps: list[TimelineStep] = [
        TimelineStep(
            order=1,
            role="primary_source",
            publisher=primary.publisher,
            published_date=primary.published_date,
            exact_wording=primary.exact_wording,
            url=primary.url,
            shift_flag="ORIGINAL",
            shift_note="Earliest verified source",
        )
    ]

    flags: list[str] = []
    diff_notes: list[str] = []
    for idx, row in enumerate(ordered[1:], start=2):
        flag, note = _compare_texts(primary.exact_wording, row.exact_wording)
        flags.append(flag)
        if note and flag != "MATCHES":
            diff_notes.append(f"{row.publisher}: {note}")
        timeline_steps.append(
            TimelineStep(
                order=idx,
                role="repeat_article",
                publisher=row.publisher,
                published_date=row.published_date,
                exact_wording=row.exact_wording,
                url=row.url,
                shift_flag=flag,  # type: ignore[arg-type]
                shift_note=note,
            )
        )

    if not flags:
        overall, note = _compare_texts(primary.exact_wording, statement.text)
        verdict: VerdictLabel = overall if overall in {"MATCHES", "ROUNDED", "CHANGED", "MISQUOTED"} else "MATCHES"  # type: ignore[assignment]
        if note:
            diff_notes.append(note)
    elif "MISQUOTED" in flags:
        verdict = "MISQUOTED"
    elif "CHANGED" in flags:
        verdict = "CHANGED"
    elif "ROUNDED" in flags:
        verdict = "ROUNDED"
    else:
        verdict = "MATCHES"

    return StatementVerdict(
        statement_id=statement.id,
        statement=statement.text,
        verdict=verdict,
        confidence=0.82,
        summary=f"Compared {len(ordered)} TinyFish-verified sources; earliest is {primary.publisher}.",
        diff_notes=diff_notes,
        primary_source=trace,
        timeline_steps=timeline_steps,
        dropped_failures=dropped_rows,
    )


async def _run_adk_agent(
    settings: Settings,
    agent_name: str,
    instruction: str,
    prompt: str,
) -> str:
    """Execute a single-turn Google ADK LlmAgent and return its final text response."""
    if not settings.has_gemini:
        raise MissingCredentialsError("GEMINI_API_KEY is not set.")

    from google.adk.agents import LlmAgent  # type: ignore
    from google.adk.runners import Runner  # type: ignore
    from google.adk.sessions import InMemorySessionService  # type: ignore
    from google.genai import types  # type: ignore

    agent = LlmAgent(
        model=settings.gemini_model,
        name=agent_name,
        description=f"Reality Check Engine {agent_name}",
        instruction=instruction,
    )
    session_service = InMemorySessionService()
    app_name = "reality_check_engine"
    user_id = "local_user"
    session_id = uuid.uuid4().hex
    await session_service.create_session(app_name=app_name, user_id=user_id, session_id=session_id)
    runner = Runner(agent=agent, app_name=app_name, session_service=session_service)

    content = types.Content(role="user", parts=[types.Part(text=prompt)])
    final_text = ""
    async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
        if event.is_final_response() and event.content and event.content.parts:
            final_text = "".join(part.text for part in event.content.parts if getattr(part, "text", None))
    return final_text


async def split_claim_with_adk(settings: Settings, claim: str) -> list[CheckableStatement]:
    """Step 01 (Split): Use ADK when GEMINI_API_KEY is present, else simple splitter."""
    if not settings.has_gemini:
        return split_claim_simple(claim)

    instruction = (
        "You split a pasted claim into atomic, independently verifiable factual statements. "
        "Return ONLY valid JSON matching {\"statements\": [{\"id\": \"s1\", \"text\": \"...\", "
        "\"entities\": [\"...\"], \"numbers_or_dates\": [\"...\"], \"key_quote\": \"...\"}]}. "
        "Keep between 1 and 4 statements, preserving exact numbers, dates, and quoted phrasing."
    )
    raw = await _run_adk_agent(settings, "claim_splitter_agent", instruction, f"Claim:\n{claim}")
    parsed = _SplitOutput.model_validate(parse_json_block(raw))
    for idx, stmt in enumerate(parsed.statements, start=1):
        if not stmt.id:
            stmt.id = f"s{idx}"
    return parsed.statements


async def rule_verdict_with_adk(
    settings: Settings,
    statement: CheckableStatement,
    trace: TraceSource | None,
    verified_rows: list[VerificationResult],
    dropped_rows: list[VerificationResult],
) -> StatementVerdict:
    """Step 05 (Verdict): Use ADK when GEMINI_API_KEY is present, else simple verdict judge."""
    if not settings.has_gemini:
        return rule_verdict_simple(statement, trace, verified_rows, dropped_rows)

    if not verified_rows:
        return rule_verdict_simple(statement, trace, verified_rows, dropped_rows)

    evidence_payload: dict[str, Any] = {
        "statement": statement.model_dump(),
        "primary_brief": trace.chain_summary[:2500] if trace else "",
        "verified_sources": [r.model_dump() for r in verified_rows],
        "dropped_failures": [r.model_dump() for r in dropped_rows],
    }
    instruction = (
        "You are a forensic fact-checking judge. Compare the statement and repeating coverage against the "
        "verified primary source. Assign EXACTLY ONE verdict from: "
        "MATCHES, ROUNDED, CHANGED, MISQUOTED, NO_SOURCE_FOUND. "
        "Order timeline_steps chronologically from earliest primary_source to repeat_article entries, "
        "using shift_flag in {ORIGINAL, MATCHES, ROUNDED, CHANGED, MISQUOTED}. "
        "Return ONLY valid JSON matching "
        "{\"verdict\": \"...\", \"confidence\": 0.9, \"summary\": \"...\", \"diff_notes\": [\"...\"], "
        "\"timeline_steps\": [{\"order\": 1, \"role\": \"primary_source\", \"publisher\": \"...\", "
        "\"published_date\": \"YYYY-MM-DD\", \"exact_wording\": \"...\", \"url\": \"https://...\", "
        "\"shift_flag\": \"ORIGINAL\", \"shift_note\": \"...\"}]}."
    )
    raw = await _run_adk_agent(
        settings,
        "verdict_judge_agent",
        instruction,
        f"Verified evidence:\n{json.dumps(evidence_payload, indent=2)}",
    )
    draft = _VerdictOutput.model_validate(parse_json_block(raw))

    steps: list[TimelineStep] = []
    for item in draft.timeline_steps:
        role = "primary_source" if item.role == "primary_source" else "repeat_article"
        flag = item.shift_flag if item.shift_flag in {"ORIGINAL", "MATCHES", "ROUNDED", "CHANGED", "MISQUOTED"} else "MATCHES"
        steps.append(
            TimelineStep(
                order=item.order,
                role=role,  # type: ignore[arg-type]
                publisher=item.publisher,
                published_date=item.published_date,
                exact_wording=item.exact_wording,
                url=item.url,
                shift_flag=flag,  # type: ignore[arg-type]
                shift_note=item.shift_note,
            )
        )

    return StatementVerdict(
        statement_id=statement.id,
        statement=statement.text,
        verdict=draft.verdict,
        confidence=draft.confidence,
        summary=draft.summary,
        diff_notes=draft.diff_notes,
        primary_source=trace,
        timeline_steps=steps,
        dropped_failures=dropped_rows,
    )
