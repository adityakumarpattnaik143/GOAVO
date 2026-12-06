"""Langfuse v5 + local span tracing with input/output payloads, scores, and trace URLs."""

from __future__ import annotations

from contextlib import contextmanager, nullcontext
import os
import time
import uuid
from typing import Any, Iterator

from backend.config import Settings
from backend.models import TraceSpanEvent


_KIND_TO_LANGFUSE_AS_TYPE = {
    "model": "generation",
    "pipeline": "chain",
    "chain": "chain",
    "agent": "agent",
    "retriever": "retriever",
    "tool": "tool",
    "python": "guardrail",
    "guardrail": "guardrail",
    "evaluator": "evaluator",
}


class RunTracer:
    """Records spans both to Langfuse v5 (with user/session/scores) and in-memory for UI display."""

    def __init__(
        self,
        settings: Settings,
        run_id: str,
        claim: str,
        user_id: str | None = None,
    ) -> None:
        self.run_id = run_id
        self.user_id = user_id or "anonymous"
        self.spans: list[TraceSpanEvent] = []
        self.langfuse_trace_id: str | None = None
        self.langfuse_trace_url: str | None = None
        self.langfuse_enabled = False
        self._lf_client: Any = None
        self._propagate_fn: Any = None
        self._host = settings.langfuse_host

        if settings.has_langfuse:
            os.environ["LANGFUSE_PUBLIC_KEY"] = settings.langfuse_public_key
            os.environ["LANGFUSE_SECRET_KEY"] = settings.langfuse_secret_key
            os.environ["LANGFUSE_BASE_URL"] = settings.langfuse_host
            os.environ["LANGFUSE_HOST"] = settings.langfuse_host
            try:
                from langfuse import get_client, propagate_attributes  # type: ignore

                self._lf_client = get_client()
                self._propagate_fn = propagate_attributes
                self.langfuse_enabled = True
            except Exception:
                self._lf_client = None
                self._propagate_fn = None
                self.langfuse_enabled = False

        self._claim = claim

    @contextmanager
    def span(
        self,
        step: str,
        kind: str,
        name: str,
        metadata: dict[str, Any] | None = None,
        input_data: Any = None,
    ) -> Iterator[dict[str, Any]]:
        """Capture timing, input/output payloads, status, and Langfuse v5 observation."""
        span_id = uuid.uuid4().hex[:12]
        start = time.perf_counter()
        bag: dict[str, Any] = dict(metadata or {})
        bag.setdefault("user", self.user_id)
        status = "ok"

        lf_ctx = None
        obs = None
        prop_ctx = nullcontext()
        if self._lf_client is not None:
            as_type = _KIND_TO_LANGFUSE_AS_TYPE.get(kind, "span")
            try:
                if self._propagate_fn is not None:
                    prop_ctx = self._propagate_fn(
                        user_id=self.user_id,
                        session_id=self.run_id,
                        tags=["reality-check-engine"],
                    )
                    prop_ctx.__enter__()
                lf_ctx = self._lf_client.start_as_current_observation(
                    as_type=as_type,
                    name=f"{step}:{name}",
                    input=input_data,
                    metadata={"run_id": self.run_id, "step": step, **bag},
                )
                obs = lf_ctx.__enter__()
                if self.langfuse_trace_id is None and hasattr(obs, "trace_id"):
                    self.langfuse_trace_id = str(obs.trace_id)
                    try:
                        self.langfuse_trace_url = self._lf_client.get_trace_url(trace_id=self.langfuse_trace_id)
                    except Exception:
                        self.langfuse_trace_url = f"{self._host}/trace/{self.langfuse_trace_id}"
            except Exception:
                lf_ctx = None
                obs = None

        try:
            yield bag
        except Exception as exc:
            status = "error"
            bag["error"] = str(exc)
            if obs is not None:
                try:
                    obs.update(level="ERROR", status_message=str(exc))
                except Exception:
                    pass
            raise
        finally:
            output_data = bag.pop("output", None)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            self.spans.append(
                TraceSpanEvent(
                    span_id=span_id,
                    step=step,
                    kind=kind,  # type: ignore[arg-type]
                    name=name,
                    status=status,  # type: ignore[arg-type]
                    duration_ms=elapsed_ms,
                    input_data=input_data,
                    output_data=output_data,
                    metadata=bag,
                )
            )
            if obs is not None:
                try:
                    obs.update(output=output_data, metadata={"run_id": self.run_id, "step": step, **bag})
                except Exception:
                    pass
            if lf_ctx is not None:
                try:
                    lf_ctx.__exit__(None, None, None)
                except Exception:
                    pass
            try:
                prop_ctx.__exit__(None, None, None)
            except Exception:
                pass

    def record_scores(
        self,
        *,
        verdict: str,
        confidence: float,
        verified_hops: int,
        dropped_failures: int,
    ) -> None:
        """Attach evaluation scores directly to the Langfuse trace."""
        if self._lf_client is None or not self.langfuse_trace_id:
            return
        try:
            self._lf_client.create_score(
                trace_id=self.langfuse_trace_id,
                name="verdict",
                value=verdict,
                data_type="CATEGORICAL",
            )
            self._lf_client.create_score(
                trace_id=self.langfuse_trace_id,
                name="confidence",
                value=float(confidence),
                data_type="NUMERIC",
            )
            self._lf_client.create_score(
                trace_id=self.langfuse_trace_id,
                name="verified_hops",
                value=float(verified_hops),
                data_type="NUMERIC",
            )
            self._lf_client.create_score(
                trace_id=self.langfuse_trace_id,
                name="dropped_failures",
                value=float(dropped_failures),
                data_type="NUMERIC",
            )
        except Exception:
            pass

    def flush(self) -> None:
        """Flush buffered events and scores to Langfuse if active."""
        if self._lf_client is not None:
            try:
                self._lf_client.flush()
            except Exception:
                pass
