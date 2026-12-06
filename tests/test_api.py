"""API endpoint tests for the Reality Check Engine FastAPI app."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.app import app


client = TestClient(app)


def test_health_endpoint() -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["tinyfish_configured"] is True
    assert "gemini_model" in body


def test_demo_endpoint_returns_6_steps_and_verdicts() -> None:
    resp = client.post("/api/demo", json={"claim": "Test claim", "demo": True})
    assert resp.status_code == 200
    body = resp.json()
    assert body["mode"] == "demo"
    assert len(body["verdicts"]) == 2
    assert body["verdicts"][0]["verdict"] == "ROUNDED"
    assert body["verdicts"][1]["verdict"] == "MISQUOTED"
    assert len(body["trace_events"]) == 6


def test_stream_demo_endpoint() -> None:
    resp = client.post("/api/check/stream", json={"claim": "Test claim", "demo": True})
    assert resp.status_code == 200
    assert "step_started" in resp.text
    assert "06 Show" in resp.text
    assert '"type": "report"' in resp.text


def test_index_serves_timeline_ui() -> None:
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Reality Check Engine" in resp.text


def test_presentation_route_serves_deck() -> None:
    resp = client.get("/presentation.html")
    assert resp.status_code == 200
    assert "Reality Check Engine — Presentation Deck" in resp.text
