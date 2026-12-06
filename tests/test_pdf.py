"""Tests for Reality Check Engine PDF report generation."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.app import app
from backend.demo_data import build_demo_report
from backend.pdf_report import build_report_pdf


client = TestClient(app)


def test_build_report_pdf_handles_unicode_and_produces_pdf_bytes() -> None:
    report = build_demo_report("Headline claimed \u201c50% drop\u201d \u2014 verified \u2192 source \U0001f50d")
    pdf_bytes = build_report_pdf(report)
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 1000


def test_pdf_endpoint_returns_attachment() -> None:
    report = build_demo_report("Sample claim for PDF export").model_dump()
    resp = client.post("/api/report/pdf", json=report)
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert "attachment;" in resp.headers.get("content-disposition", "")
    assert resp.content.startswith(b"%PDF-")
