"""SQLite persistence for users, fact-check runs, and Langfuse/execution traces."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any, Iterator

from backend.demo_data import build_demo_report
from backend.models import RealityCheckReport


@dataclass(frozen=True)
class UserRecord:
    """Authenticated user row (never exposes password_hash in API responses)."""

    id: int
    username: str
    full_name: str
    email: str
    role: str
    signature_text: str
    is_active: bool
    created_at: str

    def to_public_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "username": self.username,
            "full_name": self.full_name,
            "email": self.email,
            "role": self.role,
            "signature_text": self.signature_text,
            "is_active": self.is_active,
            "created_at": self.created_at,
        }


SAMPLE_CREDENTIALS = {
    "admin": {"username": "admin", "password": "Admin@12345", "full_name": "System Administrator", "role": "admin"},
    "users": [
        {"username": "Adityakumar", "password": "user@123", "full_name": "Aditya WIPRO", "email": "adityawipro.com"},
        {"username": "aditya", "password": "Aditya@123", "full_name": "Aditya Kumar Pattnaik", "email": "aditya@realitycheck.local"},
        {"username": "priya", "password": "Priya@123", "full_name": "Priya Sharma", "email": "priya@realitycheck.local"},
        {"username": "rohan", "password": "Rohan@123", "full_name": "Rohan Verma", "email": "rohan@realitycheck.local"},
    ],
}


@contextmanager
def _connect(db_path: Path) -> Iterator[sqlite3.Connection]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _row_to_user(row: sqlite3.Row) -> UserRecord:
    return UserRecord(
        id=int(row["id"]),
        username=str(row["username"]),
        full_name=str(row["full_name"]),
        email=str(row["email"]),
        role=str(row["role"]),
        signature_text=str(row["signature_text"]),
        is_active=bool(row["is_active"]),
        created_at=str(row["created_at"]),
    )


def init_db(db_path: Path) -> None:
    """Create tables and idempotently seed admin + sample users and initial checks."""
    from backend.auth import hash_password

    with _connect(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('admin', 'user')),
                password_hash TEXT NOT NULL,
                signature_text TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS checks (
                id TEXT PRIMARY KEY,
                user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                claim TEXT NOT NULL,
                mode TEXT NOT NULL,
                primary_verdict TEXT NOT NULL,
                statements_count INTEGER NOT NULL,
                verified_hops INTEGER NOT NULL,
                dropped_failures INTEGER NOT NULL,
                latency_ms REAL NOT NULL,
                langfuse_trace_id TEXT,
                langfuse_enabled INTEGER NOT NULL DEFAULT 0,
                report_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )

        existing_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if existing_count == 0:
            now = datetime.now(timezone.utc).isoformat()
            admin_info = SAMPLE_CREDENTIALS["admin"]
            conn.execute(
                """
                INSERT INTO users (username, full_name, email, role, password_hash, signature_text, is_active, created_at)
                VALUES (?, ?, ?, 'admin', ?, ?, 1, ?)
                """,
                (
                    admin_info["username"],
                    admin_info["full_name"],
                    "admin@realitycheck.local",
                    hash_password(admin_info["password"]),
                    admin_info["full_name"],
                    now,
                ),
            )
            for u in SAMPLE_CREDENTIALS["users"]:
                conn.execute(
                    """
                    INSERT INTO users (username, full_name, email, role, password_hash, signature_text, is_active, created_at)
                    VALUES (?, ?, ?, 'user', ?, ?, 1, ?)
                    """,
                    (
                        u["username"],
                        u["full_name"],
                        u["email"],
                        hash_password(u["password"]),
                        u["full_name"],
                        now,
                    ),
                )

            # Seed sample fact-check history for Aditya and Priya so dashboards & trace views are populated.
            aditya_id = conn.execute("SELECT id FROM users WHERE username = 'aditya'").fetchone()[0]
            priya_id = conn.execute("SELECT id FROM users WHERE username = 'priya'").fetchone()[0]

            seed_samples = [
                (
                    aditya_id,
                    'Tech headlines claimed: "OpenAI\'s new benchmark model cut inference costs by 50% across every task and eliminated hallucinations."',
                ),
                (
                    priya_id,
                    "Mistral Vibe is an open-source coding agent for your terminal.",
                ),
            ]
            for owner_id, claim_text in seed_samples:
                demo = build_demo_report(claim_text)
                if "Mistral" in claim_text:
                    demo.verdicts[0].verdict = "MATCHES"
                    demo.verdicts[0].summary = "Verified against official Mistral Vibe repository and PyPI release."
                primary_v = demo.verdicts[0].verdict if demo.verdicts else "NO_SOURCE_FOUND"
                hops = sum(len(v.timeline_steps) for v in demo.verdicts)
                dropped = sum(len(v.dropped_failures) for v in demo.verdicts)
                total_ms = sum(s.duration_ms for s in demo.trace_events)
                conn.execute(
                    """
                    INSERT INTO checks (
                        id, user_id, claim, mode, primary_verdict, statements_count,
                        verified_hops, dropped_failures, latency_ms, langfuse_trace_id,
                        langfuse_enabled, report_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        demo.run_id,
                        owner_id,
                        demo.claim,
                        "demo",
                        primary_v,
                        len(demo.statements),
                        hops,
                        dropped,
                        round(total_ms, 2),
                        demo.langfuse_trace_id,
                        0,
                        json.dumps(demo.model_dump()),
                        demo.created_at,
                    ),
                )


def authenticate_user(db_path: Path, username: str, password: str) -> UserRecord | None:
    """Verify username and password and return active UserRecord if valid."""
    from backend.auth import verify_password

    init_db(db_path)
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
            (username.strip(),),
        ).fetchone()
    if not row or not bool(row["is_active"]):
        return None
    if not verify_password(password, str(row["password_hash"])):
        return None
    return _row_to_user(row)


def get_user_by_id(db_path: Path, user_id: int) -> UserRecord | None:
    init_db(db_path)
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return _row_to_user(row) if row else None


def list_users(db_path: Path, query: str = "") -> list[dict[str, Any]]:
    """Return users with their check counts, filtered optionally by search query."""
    init_db(db_path)
    q = f"%{query.strip()}%"
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT u.*, COUNT(c.id) AS total_checks,
                   MAX(c.created_at) AS last_check_at
            FROM users u
            LEFT JOIN checks c ON c.user_id = u.id
            WHERE (? = '%%' OR u.username LIKE ? OR u.full_name LIKE ? OR u.email LIKE ?)
            GROUP BY u.id
            ORDER BY CASE WHEN u.role = 'admin' THEN 0 ELSE 1 END, u.id ASC
            """,
            (q, q, q, q),
        ).fetchall()
    result: list[dict[str, Any]] = []
    for row in rows:
        item = _row_to_user(row).to_public_dict()
        item["total_checks"] = int(row["total_checks"] or 0)
        item["last_check_at"] = row["last_check_at"]
        result.append(item)
    return result


def create_user(
    db_path: Path,
    username: str,
    full_name: str,
    email: str,
    password: str,
    role: str = "user",
    signature_text: str | None = None,
) -> UserRecord:
    from backend.auth import hash_password

    init_db(db_path)
    now = datetime.now(timezone.utc).isoformat()
    sig = (signature_text or full_name).strip()
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO users (username, full_name, email, role, password_hash, signature_text, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (username.strip(), full_name.strip(), email.strip(), role, hash_password(password), sig, now),
        )
        new_id = int(cur.lastrowid)
        row = conn.execute("SELECT * FROM users WHERE id = ?", (new_id,)).fetchone()
    assert row is not None
    return _row_to_user(row)


def update_user(
    db_path: Path,
    user_id: int,
    *,
    full_name: str | None = None,
    email: str | None = None,
    role: str | None = None,
    signature_text: str | None = None,
    is_active: bool | None = None,
    password: str | None = None,
) -> UserRecord | None:
    from backend.auth import hash_password

    init_db(db_path)
    updates: list[str] = []
    params: list[Any] = []
    if full_name is not None:
        updates.append("full_name = ?")
        params.append(full_name.strip())
    if email is not None:
        updates.append("email = ?")
        params.append(email.strip())
    if role is not None:
        updates.append("role = ?")
        params.append(role)
    if signature_text is not None:
        updates.append("signature_text = ?")
        params.append(signature_text.strip())
    if is_active is not None:
        updates.append("is_active = ?")
        params.append(1 if is_active else 0)
    if password:
        updates.append("password_hash = ?")
        params.append(hash_password(password))

    with _connect(db_path) as conn:
        if updates:
            params.append(user_id)
            conn.execute(f"UPDATE users SET {', '.join(updates)} WHERE id = ?", params)
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return _row_to_user(row) if row else None


def delete_user(db_path: Path, user_id: int) -> bool:
    init_db(db_path)
    with _connect(db_path) as conn:
        cur = conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        return cur.rowcount > 0


def save_check(db_path: Path, report: RealityCheckReport, user_id: int | None) -> None:
    """Persist a completed RealityCheckReport for user dashboards & trace explorer."""
    init_db(db_path)
    primary_verdict = report.verdicts[0].verdict if report.verdicts else "NO_SOURCE_FOUND"
    hops = sum(len(v.timeline_steps) for v in report.verdicts)
    dropped = sum(len(v.dropped_failures) for v in report.verdicts)
    pipeline_span = next((s for s in report.trace_events if s.step == "00 Pipeline"), None)
    latency_ms = pipeline_span.duration_ms if pipeline_span else sum(s.duration_ms for s in report.trace_events)

    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO checks (
                id, user_id, claim, mode, primary_verdict, statements_count,
                verified_hops, dropped_failures, latency_ms, langfuse_trace_id,
                langfuse_enabled, report_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                report.run_id,
                user_id,
                report.claim,
                report.mode,
                primary_verdict,
                len(report.statements),
                hops,
                dropped,
                round(float(latency_ms), 2),
                report.langfuse_trace_id,
                1 if report.langfuse_enabled else 0,
                json.dumps(report.model_dump()),
                report.created_at,
            ),
        )


def list_checks(
    db_path: Path,
    *,
    user_id: int | None = None,
    query: str = "",
    verdict: str = "",
    limit: int = 100,
) -> list[dict[str, Any]]:
    """List fact checks with owner metadata, sorted newest first."""
    init_db(db_path)
    q = f"%{query.strip()}%"
    v_filter = verdict.strip().upper()
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT c.id, c.user_id, c.claim, c.mode, c.primary_verdict,
                   c.statements_count, c.verified_hops, c.dropped_failures,
                   c.latency_ms, c.langfuse_trace_id, c.langfuse_enabled,
                   c.created_at, c.report_json,
                   u.username, u.full_name
            FROM checks c
            LEFT JOIN users u ON u.id = c.user_id
            WHERE (? IS NULL OR c.user_id = ?)
              AND (? = '%%' OR c.claim LIKE ?)
              AND (? = '' OR c.primary_verdict = ?)
            ORDER BY c.created_at DESC
            LIMIT ?
            """,
            (user_id, user_id, q, q, v_filter, v_filter, limit),
        ).fetchall()

    items: list[dict[str, Any]] = []
    for row in rows:
        report_data = json.loads(row["report_json"])
        items.append(
            {
                "run_id": row["id"],
                "user_id": row["user_id"],
                "username": row["username"] or "anonymous",
                "full_name": row["full_name"] or "Guest",
                "claim": row["claim"],
                "mode": row["mode"],
                "primary_verdict": row["primary_verdict"],
                "statements_count": int(row["statements_count"]),
                "verified_hops": int(row["verified_hops"]),
                "dropped_failures": int(row["dropped_failures"]),
                "latency_ms": float(row["latency_ms"]),
                "langfuse_trace_id": row["langfuse_trace_id"],
                "langfuse_trace_url": report_data.get("langfuse_trace_url"),
                "langfuse_enabled": bool(row["langfuse_enabled"]),
                "created_at": row["created_at"],
                "trace_events": report_data.get("trace_events", []),
            }
        )
    return items


def get_check_report(db_path: Path, run_id: str) -> tuple[dict[str, Any], int | None] | None:
    """Fetch a stored full RealityCheckReport and its owner user_id."""
    init_db(db_path)
    with _connect(db_path) as conn:
        row = conn.execute("SELECT user_id, report_json FROM checks WHERE id = ?", (run_id,)).fetchone()
    if not row:
        return None
    return json.loads(row["report_json"]), row["user_id"]
