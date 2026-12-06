"""FastAPI server for the Reality Check Engine and Timeline UI."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.adk_agents import MissingCredentialsError
from backend.config import PROJECT_ROOT, get_settings
from backend.demo_data import SAMPLE_CLAIM, build_demo_report
from backend.models import RealityCheckReport
from backend.pdf_report import build_report_pdf
from backend.pipeline import run_reality_check
from backend.tinyfish_client import TinyFishError


FRONTEND_DIR = PROJECT_ROOT / "frontend"

app = FastAPI(title="Reality Check Engine", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class CheckRequest(BaseModel):
    """Request payload for running a Reality Check."""

    claim: str = Field(..., min_length=5, max_length=8000)
    target_rows: int = Field(default=6, ge=1, le=30)
    demo: bool = False


@app.get("/api/health")
def health() -> dict[str, Any]:
    """Return environment readiness without exposing secret values."""
    settings = get_settings()
    return {
        "status": "ok",
        "tinyfish_configured": settings.has_tinyfish,
        "gemini_configured": settings.has_gemini,
        "gemini_model": settings.gemini_model,
        "langfuse_configured": settings.has_langfuse,
        "sample_claim": SAMPLE_CLAIM,
    }


@app.post("/api/demo")
def demo_check(req: CheckRequest | None = None) -> dict[str, Any]:
    """Return a deterministic demo Timeline report for UI preview."""
    claim = req.claim if req else SAMPLE_CLAIM
    return build_demo_report(claim).model_dump()


@app.post("/api/report/pdf")
def export_report_pdf(report: RealityCheckReport) -> Response:
    """Generate a downloadable PDF verification report from a completed check."""
    pdf_bytes = build_report_pdf(report)
    safe_id = "".join(ch for ch in report.run_id if ch.isalnum() or ch in "-_") or "report"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="reality-check-{safe_id}.pdf"'},
    )


@app.post("/api/check")
async def check_claim(req: CheckRequest) -> dict[str, Any]:
    """Run the 6-step Reality Check pipeline synchronously and return the full report."""
    if req.demo:
        return build_demo_report(req.claim).model_dump()

    settings = get_settings()
    try:
        report = await run_reality_check(req.claim, settings, ledger_target_rows=req.target_rows)
        return report.model_dump()
    except MissingCredentialsError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except TinyFishError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/check/stream")
async def check_claim_stream(req: CheckRequest) -> StreamingResponse:
    """Stream step-by-step SSE events for the 6-step Reality Check pipeline."""
    if req.demo:
        async def demo_stream():
            for step in ("01 Split", "02 Ledger", "03 Trace", "04 Verify", "05 Verdict", "06 Show"):
                yield f"data: {json.dumps({'type': 'step_started', 'step': step})}\n\n"
                await asyncio.sleep(0.18)
                yield f"data: {json.dumps({'type': 'step_completed', 'step': step})}\n\n"
            report = build_demo_report(req.claim).model_dump()
            yield f"data: {json.dumps({'type': 'report', 'report': report})}\n\n"

        return StreamingResponse(demo_stream(), media_type="text/event-stream")

    settings = get_settings()
    queue: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()

    async def emit(event: dict[str, Any]) -> None:
        await queue.put(event)

    async def worker() -> None:
        try:
            await run_reality_check(req.claim, settings, ledger_target_rows=req.target_rows, emit=emit)
        except (MissingCredentialsError, TinyFishError, Exception) as exc:
            await queue.put({"type": "error", "message": str(exc)})
        finally:
            await queue.put(None)

    asyncio.create_task(worker())

    async def event_stream():
        while True:
            item = await queue.get()
            if item is None:
                break
            yield f"data: {json.dumps(item)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
def index() -> FileResponse:
    """Serve the Reality Check Engine Timeline UI."""
    return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.get("/styles.css")
def styles_css() -> FileResponse:
    """Serve frontend stylesheet when opened directly from FastAPI root."""
    return FileResponse(str(FRONTEND_DIR / "styles.css"))


@app.get("/app.js")
def app_js() -> FileResponse:
    """Serve frontend script when opened directly from FastAPI root."""
    return FileResponse(str(FRONTEND_DIR / "app.js"))


@app.get("/presentation.html")
def presentation_html() -> FileResponse:
    """Serve the interactive slide deck presentation."""
    return FileResponse(str(FRONTEND_DIR / "presentation.html"))
