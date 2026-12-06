"""Tests for authentication, user dashboard, signed summary PDF, Langfuse traces, and admin RBAC."""

from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient
import pytest

from backend.app import app


@pytest.fixture()
def isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    db_file = tmp_path / "test_rce.db"
    monkeypatch.setenv("DB_PATH", str(db_file))
    return db_file


def _login(client: TestClient, username: str, password: str) -> str:
    resp = client.post("/api/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def test_user_login_dashboard_check_and_signed_pdf(isolated_db: Path) -> None:
    client = TestClient(app)

    bad = client.post("/api/auth/login", json={"username": "aditya", "password": "wrong"})
    assert bad.status_code == 401

    token = _login(client, "aditya", "Aditya@123")
    headers = {"Authorization": f"Bearer {token}"}

    dash_before = client.get("/api/dashboard", headers=headers)
    assert dash_before.status_code == 200
    before_count = dash_before.json()["stats"]["total_facts"]
    assert before_count >= 1

    # Run a demo check as aditya and confirm count increments
    chk = client.post("/api/demo", json={"claim": "New claim tested by Aditya", "demo": True}, headers=headers)
    assert chk.status_code == 200
    run_id = chk.json()["run_id"]

    dash_after = client.get("/api/dashboard", headers=headers)
    assert dash_after.status_code == 200
    assert dash_after.json()["stats"]["total_facts"] == before_count + 1

    # Reload saved report
    saved = client.get(f"/api/dashboard/checks/{run_id}", headers=headers)
    assert saved.status_code == 200
    assert saved.json()["claim"] == "New claim tested by Aditya"

    # Generate signed PDF of the user's performed fact-check list
    pdf_resp = client.post("/api/dashboard/pdf", json={}, headers=headers)
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert "fact-checks-aditya.pdf" in pdf_resp.headers.get("content-disposition", "")
    assert pdf_resp.content.startswith(b"%PDF-")

    # Regular user cannot access admin routes
    forbidden = client.get("/api/admin/users", headers=headers)
    assert forbidden.status_code == 403


def test_admin_crud_search_and_trace_explorer(isolated_db: Path) -> None:
    client = TestClient(app)
    admin_token = _login(client, "admin", "Admin@12345")
    headers = {"Authorization": f"Bearer {admin_token}"}

    # Search seeded users
    search = client.get("/api/admin/users?q=priya", headers=headers)
    assert search.status_code == 200
    users = search.json()["users"]
    assert any(u["username"] == "priya" for u in users)

    # Create a user
    created = client.post(
        "/api/admin/users",
        json={
            "username": "meera",
            "full_name": "Meera Nair",
            "email": "meera@realitycheck.local",
            "password": "Meera@123",
            "role": "user",
            "signature_text": "Meera N.",
        },
        headers=headers,
    )
    assert created.status_code == 201
    new_id = created.json()["user"]["id"]

    # View user detail
    detail = client.get(f"/api/admin/users/{new_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["user"]["username"] == "meera"

    # Edit user
    edited = client.patch(
        f"/api/admin/users/{new_id}",
        json={"full_name": "Meera Nair Updated", "signature_text": "M. Nair"},
        headers=headers,
    )
    assert edited.status_code == 200
    assert edited.json()["user"]["full_name"] == "Meera Nair Updated"

    # New user can log in
    meera_token = _login(client, "meera", "Meera@123")
    assert meera_token

    # Trace explorer works for admin
    traces = client.get("/api/traces", headers=headers)
    assert traces.status_code == 200
    assert traces.json()["summary"]["total_traces"] >= 2

    # Delete user
    deleted = client.delete(f"/api/admin/users/{new_id}", headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True

    # Deleted user can no longer log in
    after_del = client.post("/api/auth/login", json={"username": "meera", "password": "Meera@123"})
    assert after_del.status_code == 401
