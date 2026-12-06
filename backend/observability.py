"""Langfuse + local span tracing for model and tool calls."""

from __future__ import annotations

from contextlib import contextmanager
import os
import time
import uuid
from typing import Any, Iterator, Literal

from backend.config import Settings
from backend.models import TraceSpanEvent


class RunTracer:
    """Records spans both to Langfuse (when configured) and in-memory for UI display."""

    def __init__(self, settings: Settings, run_id: str, claim: str) -> None:
        self.run_id = run_id
        self.spans: list[TraceSpanEvent] = []
        self.langfuse_trace_id: str | None = None
        self.langfuse_enabled = False
        self._lf_client: Any = None

        if settings.has_langfuse:
            os.environ.setdefault("LANGFUSE_PUBLIC_KEY", settings.langfuse_public_key)
            os.environ.setdefault("LANGFUSE_SECRET_KEY", settings.langfuse_secret_key)
            os.environ.setdefault("LANGFUSE_HOST", settings.langfuse_host)
            try:
                from langfuse import get_client  # type: ignore

                self._lf_client = get_client()
                self.langfuse_enabled = True
            except Exception:
                self._lf_client = None
                self.langfuse_enabled = False

        self._claim = claim

    @contextmanager
    def span(
        self,
        step: str,
        kind: Literal["model", "tool", "python", "pipeline"],
        name: str,
        metadata: dict[str, Any] | None = None,
    ) -> Iterator[dict[str, Any]]:
        """Context manager capturing timing, status, and optional Langfuse observation."""
        span_id = uuid.uuid4().hex[:12]
        start = time.perf_counter()
        bag: dict[str, Any] = dict(metadata or {})
        status: Literal["ok", "error", "skipped"] = "ok"

        lf_ctx = None
        if self._lf_client is not None:
            as_type = "generation" if kind == "model" else "span"
            try:
                lf_ctx = self._lf_client.start_as_current_observation(
                    as_type=as_type,
                    name=f"{step}:{name}",
                    metadata={"run_id": self.run_id, "step": step, **bag},
                )
                obs = lf_ctx.__enter__()
                if self.langfuse_trace_id is None and hasattr(obs, "trace_id"):
                    self.langfuse_trace_id = str(obs.trace_id)
            except Exception:
                lf_ctx = None

        try:
            yield bag
        except Exception as exc:
            status = "error"
            bag["error"] = str(exc)
            raise
        finally:
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            self.spans.append(
                TraceSpanEvent(
                    span_id=span_id,
                    step=step,
                    kind=kind,
                    name=name,
                    status=status,
                    duration_ms=elapsed_ms,
                    metadata=bag,
                )
            )
            if lf_ctx is not None:
                try:
                    lf_ctx.__exit__(None, None, None)
                except Exception:
                    pass

    def flush(self) -> None:
        """Flush buffered events to Langfuse if active."""
        if self._lf_client is not None:
            try:
                self._lf_client.flush()
            except Exception:
                pass
