"""FastAPI server for Reality Check Engine with Auth, User Dashboard, Admin Console, Langfuse Traces, and PDF Export."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone
import json
import sqlite3
from typing import Any, Literal
from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.adk_agents import MissingCredentialsError
from backend.auth import create_access_token, get_current_user, get_optional_user, require_admin
from backend.config import PROJECT_ROOT, get_settings
from backend.database import (
    UserRecord,
    authenticate_user,
    create_user,
    delete_user,
    get_check_report,
    get_user_by_id,
    init_db,
    list_checks,
    list_users,
    save_check,
    update_user,
)
from backend.demo_data import SAMPLE_CLAIM, build_demo_report
from backend.pdf_report import build_report_pdf, build_user_history_pdf
from backend.pipeline import run_reality_check
from backend.tinyfish_client import TinyFishError


FRONTEND_DIR = PROJECT_ROOT / "frontend"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db(get_settings().db_path)
    yield


app = FastAPI(title="Reality Check Engine", version="2.0.0", lifespan=lifespan)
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


class LoginRequest(BaseModel):
    """Credentials payload for user or admin sign-in."""

    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)


class AdminCreateUserRequest(BaseModel):
    """Admin request to create a new user account."""

    username: str = Field(..., min_length=2, max_length=64)
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=3, max_length=160)
    password: str = Field(..., min_length=4, max_length=128)
    role: Literal["user", "admin"] = "user"
    signature_text: str | None = Field(default=None, max_length=120)


class AdminUpdateUserRequest(BaseModel):
    """Admin request to update an existing user's details."""

    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    email: str | None = Field(default=None, min_length=3, max_length=160)
    role: Literal["user", "admin"] | None = None
    signature_text: str | None = Field(default=None, max_length=120)
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=4, max_length=128)


class DashboardPdfRequest(BaseModel):
    """Optional filter when exporting the signed user fact-check list PDF."""

    query: str = ""
    verdict: str = ""


@app.get("/api/health")
def health() -> dict[str, Any]:
    """Return environment readiness without exposing secret values."""
    settings = get_settings()
    init_db(settings.db_path)
    return {
        "status": "ok",
        "tinyfish_configured": settings.has_tinyfish,
        "gemini_configured": settings.has_gemini,
        "gemini_model": settings.gemini_model,
        "langfuse_configured": settings.has_langfuse,
        "langfuse_host": settings.langfuse_host,
        "sample_claim": SAMPLE_CLAIM,
    }


# ── Authentication ──────────────────────────────────────────────────────────

@app.post("/api/auth/login")
def login(req: LoginRequest) -> dict[str, Any]:
    """Authenticate user or admin credentials and return a signed Bearer token."""
    settings = get_settings()
    user = authenticate_user(settings.db_path, req.username, req.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password, or account is disabled.",
        )
    token = create_access_token(user, settings.auth_secret)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user.to_public_dict(),
    }


@app.get("/api/auth/me")
def me(user: UserRecord = Depends(get_current_user)) -> dict[str, Any]:
    """Return the current authenticated user's profile and check count."""
    settings = get_settings()
    checks = list_checks(settings.db_path, user_id=user.id)
    return {
        "user": user.to_public_dict(),
        "total_checks": len(checks),
    }


# ── Fact-Check Pipeline ─────────────────────────────────────────────────────

@app.post("/api/demo")
def demo_check(
    req: CheckRequest | None = None,
    user: UserRecord | None = Depends(get_optional_user),
) -> dict[str, Any]:
    """Return a deterministic demo Timeline report (persisted if signed in)."""
    claim = req.claim if req else SAMPLE_CLAIM
    report = build_demo_report(claim)
    if user is not None:
        save_check(get_settings().db_path, report, user.id)
    return report.model_dump()


@app.post("/api/check")
async def check_claim(
    req: CheckRequest,
    user: UserRecord | None = Depends(get_optional_user),
) -> dict[str, Any]:
    """Run the 6-step Reality Check pipeline and persist if authenticated."""
    settings = get_settings()
    if req.demo:
        report = build_demo_report(req.claim)
        if user is not None:
            save_check(settings.db_path, report, user.id)
        return report.model_dump()

    try:
        report = await run_reality_check(
            req.claim,
            settings,
            ledger_target_rows=req.target_rows,
            user_label=user.username if user else None,
        )
        if user is not None:
            save_check(settings.db_path, report, user.id)
        return report.model_dump()
    except MissingCredentialsError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except TinyFishError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/check/stream")
async def check_claim_stream(
    req: CheckRequest,
    user: UserRecord | None = Depends(get_optional_user),
) -> StreamingResponse:
    """Stream step-by-step SSE events for the 6-step Reality Check pipeline."""
    settings = get_settings()
    if req.demo:
        async def demo_stream():
            for step in ("01 Split", "02 Ledger", "03 Trace", "04 Verify", "05 Verdict", "06 Show"):
                yield f"data: {json.dumps({'type': 'step_started', 'step': step})}\n\n"
                await asyncio.sleep(0.14)
                yield f"data: {json.dumps({'type': 'step_completed', 'step': step})}\n\n"
            report = build_demo_report(req.claim)
            if user is not None:
                save_check(settings.db_path, report, user.id)
            yield f"data: {json.dumps({'type': 'report', 'report': report.model_dump()})}\n\n"

        return StreamingResponse(demo_stream(), media_type="text/event-stream")

    queue: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()

    async def emit(event: dict[str, Any]) -> None:
        await queue.put(event)

    async def worker() -> None:
        try:
            report = await run_reality_check(
                req.claim,
                settings,
                ledger_target_rows=req.target_rows,
                emit=emit,
                user_label=user.username if user else None,
            )
            if user is not None:
                save_check(settings.db_path, report, user.id)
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


@app.post("/api/report/pdf")
def export_report_pdf(
    report: dict[str, Any],
    user: UserRecord | None = Depends(get_optional_user),
) -> Response:
    """Generate a downloadable PDF verification report from a completed check."""
    from backend.models import RealityCheckReport

    parsed = RealityCheckReport.model_validate(report)
    pdf_bytes = build_report_pdf(parsed, user=user)
    safe_id = "".join(ch for ch in parsed.run_id if ch.isalnum() or ch in "-_") or "report"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="reality-check-{safe_id}.pdf"'},
    )


# ── User Dashboard & Observability / Langfuse Trace Explorer ────────────────

@app.get("/api/dashboard")
def user_dashboard(
    q: str = Query(default=""),
    verdict: str = Query(default=""),
    user: UserRecord = Depends(get_current_user),
) -> dict[str, Any]:
    """Return user's fact-check count, verdict breakdown, and check history."""
    settings = get_settings()
    all_user_checks = list_checks(settings.db_path, user_id=user.id)
    filtered = list_checks(settings.db_path, user_id=user.id, query=q, verdict=verdict)

    verdict_counts: dict[str, int] = {}
    for item in all_user_checks:
        pv = item["primary_verdict"]
        verdict_counts[pv] = verdict_counts.get(pv, 0) + 1

    avg_latency = (
        round(sum(c["latency_ms"] for c in all_user_checks) / len(all_user_checks), 1)
        if all_user_checks
        else 0.0
    )
    return {
        "user": user.to_public_dict(),
        "stats": {
            "total_facts": len(all_user_checks),
            "verified_hops": sum(c["verified_hops"] for c in all_user_checks),
            "dropped_failures": sum(c["dropped_failures"] for c in all_user_checks),
            "avg_latency_ms": avg_latency,
            "verdict_counts": verdict_counts,
        },
        "checks": filtered,
    }


@app.get("/api/dashboard/checks/{run_id}")
def get_saved_check(
    run_id: str,
    user: UserRecord = Depends(get_current_user),
) -> dict[str, Any]:
    """Fetch a stored full check report for re-opening in the Timeline UI."""
    settings = get_settings()
    found = get_check_report(settings.db_path, run_id)
    if not found:
        raise HTTPException(status_code=404, detail="Fact check not found.")
    report_dict, owner_id = found
    if user.role != "admin" and owner_id != user.id:
        raise HTTPException(status_code=403, detail="Access denied to this fact check.")
    return report_dict


@app.post("/api/dashboard/pdf")
def export_dashboard_pdf(
    req: DashboardPdfRequest | None = None,
    user: UserRecord = Depends(get_current_user),
) -> Response:
    """Generate a signed PDF containing the user's performed fact-check list."""
    settings = get_settings()
    q = req.query if req else ""
    v = req.verdict if req else ""
    checks = list_checks(settings.db_path, user_id=user.id, query=q, verdict=v)
    ts = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
    pdf_bytes = build_user_history_pdf(user, checks, generated_at=ts)
    safe_user = "".join(ch for ch in user.username if ch.isalnum() or ch in "-_") or "user"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="fact-checks-{safe_user}.pdf"'},
    )


@app.get("/api/traces")
def trace_explorer(
    q: str = Query(default=""),
    verdict: str = Query(default=""),
    user_id: int | None = Query(default=None),
    user: UserRecord = Depends(get_current_user),
) -> dict[str, Any]:
    """Langfuse-style execution trace explorer across runs and spans."""
    settings = get_settings()
    scoped_user_id = user_id if user.role == "admin" else user.id
    runs = list_checks(settings.db_path, user_id=scoped_user_id, query=q, verdict=verdict, limit=60)

    total_spans = sum(len(r.get("trace_events", [])) for r in runs)
    error_spans = sum(
        1 for r in runs for sp in r.get("trace_events", []) if sp.get("status") == "error"
    )
    avg_ms = round(sum(r["latency_ms"] for r in runs) / len(runs), 1) if runs else 0.0
    return {
        "langfuse_configured": settings.has_langfuse,
        "langfuse_host": settings.langfuse_host,
        "summary": {
            "total_traces": len(runs),
            "total_spans": total_spans,
            "error_spans": error_spans,
            "avg_trace_ms": avg_ms,
        },
        "traces": runs,
    }


# ── Admin Console (Strict Admin RBAC) ───────────────────────────────────────

@app.get("/api/admin/users")
def admin_list_users(
    q: str = Query(default=""),
    _admin: UserRecord = Depends(require_admin),
) -> dict[str, Any]:
    """Admin-only: search and list all users with check statistics."""
    settings = get_settings()
    users = list_users(settings.db_path, query=q)
    return {"users": users, "total": len(users)}


@app.get("/api/admin/users/{user_id}")
def admin_get_user_detail(
    user_id: int,
    _admin: UserRecord = Depends(require_admin),
) -> dict[str, Any]:
    """Admin-only: inspect a single user's details, stats, and performed checks."""
    settings = get_settings()
    target = get_user_by_id(settings.db_path, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    checks = list_checks(settings.db_path, user_id=target.id)
    return {
        "user": target.to_public_dict(),
        "total_checks": len(checks),
        "checks": checks,
    }


@app.post("/api/admin/users", status_code=status.HTTP_201_CREATED)
def admin_create_user(
    req: AdminCreateUserRequest,
    _admin: UserRecord = Depends(require_admin),
) -> dict[str, Any]:
    """Admin-only: create a new user or admin account."""
    settings = get_settings()
    try:
        created = create_user(
            settings.db_path,
            username=req.username,
            full_name=req.full_name,
            email=req.email,
            password=req.password,
            role=req.role,
            signature_text=req.signature_text,
        )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail=f"Username '{req.username}' already exists.") from exc
    return {"user": created.to_public_dict()}


@app.patch("/api/admin/users/{user_id}")
def admin_edit_user(
    user_id: int,
    req: AdminUpdateUserRequest,
    _admin: UserRecord = Depends(require_admin),
) -> dict[str, Any]:
    """Admin-only: edit user profile, role, active state, signature, or password."""
    settings = get_settings()
    updated = update_user(
        settings.db_path,
        user_id,
        full_name=req.full_name,
        email=req.email,
        role=req.role,
        signature_text=req.signature_text,
        is_active=req.is_active,
        password=req.password,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="User not found.")
    return {"user": updated.to_public_dict()}


@app.delete("/api/admin/users/{user_id}")
def admin_delete_user(
    user_id: int,
    admin: UserRecord = Depends(require_admin),
) -> dict[str, Any]:
    """Admin-only: delete a user account (self-deletion blocked)."""
    if user_id == admin.id:
        raise HTTPException(status_code=400, detail="Cannot delete the currently logged-in admin account.")
    settings = get_settings()
    deleted = delete_user(settings.db_path, user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="User not found.")
    return {"deleted": True, "user_id": user_id}


# ── Static Frontend Routes ──────────────────────────────────────────────────

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.get("/styles.css")
def styles_css() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "styles.css"))


@app.get("/app.js")
def app_js() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "app.js"))


@app.get("/presentation.html")
def presentation_html() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "presentation.html"))
