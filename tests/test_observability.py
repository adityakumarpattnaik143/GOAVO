"""Observability and Langfuse v5 tracer unit tests."""

from __future__ import annotations

from contextlib import contextmanager
from types import SimpleNamespace
import sys

from fastapi.testclient import TestClient

from backend.app import app
from backend.config import Settings
from backend.observability import RunTracer


def test_run_tracer_local_records_io_and_kinds() -> None:
    settings = Settings(
        tinyfish_api_key="",
        tinyfish_base_url="https://agent.tinyfish.ai",
        gemini_api_key="",
        gemini_model="gemini-2.5-flash",
        langfuse_public_key="",
        langfuse_secret_key="",
    )
    tracer = RunTracer(settings=settings, run_id="run-local-1", claim="Test claim", user_id="aditya")

    with tracer.span("00 Pipeline", "chain", "Root", input_data={"claim": "Test claim"}) as sp:
        sp["output"] = {"status": "ok"}

    with tracer.span("01 Split", "retriever", "Split", input_data={"raw": "x"}) as sp:
        sp["output"] = {"rows": 2}

    assert tracer.langfuse_enabled is False
    assert len(tracer.spans) == 2
    assert tracer.spans[0].kind == "chain"
    assert tracer.spans[0].input_data == {"claim": "Test claim"}
    assert tracer.spans[0].output_data == {"status": "ok"}
    assert tracer.spans[1].kind == "retriever"
    assert tracer.spans[1].output_data == {"rows": 2}


def test_run_tracer_langfuse_v5_integration_mocked(monkeypatch) -> None:
    observed_calls: list[dict] = []
    scores: list[dict] = []
    propagated: list[dict] = []
    flushed = {"count": 0}

    class FakeObservation:
        def __init__(self, trace_id: str) -> None:
            self.trace_id = trace_id
            self.updated: list[dict] = []

        def update(self, **kwargs) -> None:
            self.updated.append(kwargs)

    class FakeLangfuseClient:
        @contextmanager
        def start_as_current_observation(self, **kwargs):
            obs = FakeObservation("lf-trace-abc123")
            observed_calls.append({"start": kwargs, "obs": obs})
            yield obs

        def get_trace_url(self, trace_id: str) -> str:
            return f"https://us.cloud.langfuse.com/trace/{trace_id}"

        def create_score(self, **kwargs) -> None:
            scores.append(kwargs)

        def flush(self) -> None:
            flushed["count"] += 1

    @contextmanager
    def fake_propagate(**kwargs):
        propagated.append(kwargs)
        yield

    fake_mod = SimpleNamespace(
        get_client=lambda: FakeLangfuseClient(),
        propagate_attributes=fake_propagate,
    )
    monkeypatch.setitem(sys.modules, "langfuse", fake_mod)

    settings = Settings(
        tinyfish_api_key="",
        tinyfish_base_url="https://agent.tinyfish.ai",
        gemini_api_key="",
        gemini_model="gemini-2.5-flash",
        langfuse_public_key="pk-lf-test",
        langfuse_secret_key="sk-lf-test",
        langfuse_host="https://us.cloud.langfuse.com",
    )
    tracer = RunTracer(settings=settings, run_id="run-lf-1", claim="Claim", user_id="priya")

    with tracer.span("00 Pipeline", "chain", "Root", input_data={"claim": "Claim"}) as sp:
        with tracer.span("04 Verify", "guardrail", "Verify", input_data={"urls": 3}) as child:
            child["output"] = {"kept": 2}
        sp["output"] = {"verdict": "ROUNDED"}

    tracer.record_scores(verdict="ROUNDED", confidence=0.91, verified_hops=2, dropped_failures=1)
    tracer.flush()

    assert tracer.langfuse_enabled is True
    assert tracer.langfuse_trace_id == "lf-trace-abc123"
    assert tracer.langfuse_trace_url == "https://us.cloud.langfuse.com/trace/lf-trace-abc123"
    assert [c["start"]["as_type"] for c in observed_calls] == ["chain", "guardrail"]
    assert observed_calls[0]["obs"].updated[-1]["output"] == {"verdict": "ROUNDED"}
    assert observed_calls[1]["obs"].updated[-1]["output"] == {"kept": 2}
    assert propagated[0]["user_id"] == "priya"
    assert propagated[0]["session_id"] == "run-lf-1"
    assert len(scores) == 4
    assert {s["name"] for s in scores} == {"verdict", "confidence", "verified_hops", "dropped_failures"}
    assert flushed["count"] == 1


def test_health_exposes_langfuse_host() -> None:
    client = TestClient(app)
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert "langfuse_host" in body
    assert "langfuse_configured" in body
