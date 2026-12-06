# Reality Check Engine — Complete Technical Documentation

**Paste any claim. Trace it to the source.**

Reality Check Engine is a full-stack forensic web-verification application combining **TinyFish Search & Fetch**, **Plain-Python anti-hallucination verification**, **Langfuse v5 Cloud telemetry (`https://us.cloud.langfuse.com`)**, **Role-Based Access Control (Admin & Analyst Dashboards)**, and **signed PDF audit dossiers**.

---

## 1. Six-Step Pipeline & Langfuse v5 Observability

| Step | Stage | Langfuse v5 `as_type` | Engine & Responsibility |
| :--- | :--- | :--- | :--- |
| **00** | **Pipeline** | `chain` | Root trace propagating `user_id`, `session_id`, tags, `get_trace_url`, and evaluation scores. |
| **01** | **Split** | `agent` / `generation` | Splits pasted claim into atomic checkable statements with numbers, dates, and entities. |
| **02** | **Ledger** | `retriever` | TinyFish `GET /v1/search` + resilient micro-batch `POST /v1/fetch` gathers repeating coverage filtered for core-term relevance. |
| **03** | **Trace** | `tool` | Locates the earliest primary announcement, official gazette, or historical record. |
| **04** | **Verify** | `guardrail` | Plain Python (`backend/verifier.py`) checks live HTTP status (`< 400`), verbatim quote existence, core-term relevance (stopping off-topic city drift like Hyderabad for Brahmapur), and chronological date order; drops failures. |
| **05** | **Verdict** | `evaluator` | Rules `MATCHES`, `ROUNDED`, `CHANGED`, `MISQUOTED`, or `NO_SOURCE_FOUND`, then logs Langfuse scores (`verdict`, `confidence`, `verified_hops`, `dropped_failures`). |
| **06** | **Show** | `chain` | Renders obsidian dark-glass timeline, SVG confidence ring, interactive span waterfall with JSON I/O inspector, clickable **OPEN IN LANGFUSE ↗** link, and signed PDF report. |

---

## 2. RBAC, Admin Privileges & User Workflows

- **Admin Console (`admin` / `Admin@12345`):**
  - Full CRUD over user accounts (`POST /api/admin/users`, `PATCH /api/admin/users/{id}`, `DELETE /api/admin/users/{id}`).
  - Live search filter + instant dropdown selector to inspect any user's profile, role, active status, PDF signature line, and past fact checks.
- **Personal User Dashboard (`Adityakumar` / `user@123`, `aditya`, `priya`, `rohan`):**
  - Displays personal **Total Facts Performed**, **Verified Hops**, **Dropped Failures**, **Avg Latency**, searchable claim table, and one-click **Signed List PDF** stamped with the analyst's Full Name, `Logged in as`, timestamp, and signature block.

---

## 3. Elaborated Live Verification: Odisha State Formation (1 April 1936)

- **Executed By:** `Adityakumar` (`Aditya WIPRO`, `adityawipro.com`)
- **Claim:** *"Odisha state formed on 1st april 1936 , and became first indian state based on langauage before independence."*
- **Run ID:** `afe08677e9fd` · **Langfuse Trace ID:** `c7d762ed8893682235a41192b370f911`
- **Langfuse URL:** `https://us.cloud.langfuse.com/project/cmxc1l9ff02bhad0ev116kp8y/traces/c7d762ed8893682235a41192b370f911`
- **Verdict Summary:** Verified across **4 primary & corroborating sources** (`historyofodisha.in`, `indiastatestory.in`, `impriindia.com`, and `rcscomp.odisha.gov.in`) confirming that Orissa Province was constituted on **1 April 1936** under the Government of India Act 1935 as India's first linguistic province 11 years before independence (celebrated annually as *Utkal Dibas*). Two secondary snippets (`indianexpress.com`, `testbook.com`) were rejected by Plain-Python verbatim quote checks.

---

## 4. API Endpoints (`backend/app.py`)

- `GET /api/health` — Readiness (`tinyfish_configured`, `gemini_configured`, `langfuse_configured`, `langfuse_host`).
- `POST /api/auth/login` & `GET /api/auth/me` — Bearer token sign-in and identity check.
- `POST /api/check` & `POST /api/check/stream` — Synchronous & SSE streaming 6-step pipeline with SQLite + Langfuse v5 persistence.
- `POST /api/demo` — Instant deterministic preview (`ROUNDED` + `MISQUOTED` + dropped HTTP 404).
- `POST /api/report/pdf` & `POST /api/dashboard/pdf` — Signed single-run and full-list user PDF exports (`fpdf2`).
- `GET /api/dashboard`, `GET /api/traces`, `GET/POST/PATCH/DELETE /api/admin/users` — Dashboard, Langfuse span explorer, and Admin RBAC APIs.

---

## 5. Key Project Files

- **Backend:** `backend/app.py`, `backend/auth.py`, `backend/database.py`, `backend/pipeline.py`, `backend/tinyfish_client.py`, `backend/verifier.py`, `backend/observability.py`, `backend/pdf_report.py`, `backend/models.py`, `backend/config.py`
- **Frontend:** `frontend/index.html`, `frontend/styles.css`, `frontend/app.js`, `frontend/presentation.html`
- **Deliverables & Trial Data:** `demo_video.mp4`, `Reality_Check_Engine.pptx`, `trail.html`, `CREDENTIALS.md`, `EXECUTION_GUIDE.md`, `STEPS_TO_DO.md`, `trial/odisha_live_report.json`, `trial/odisha_signed_report.pdf`, `trial/adityakumar_dashboard_signed.pdf`
- **Tests (20/20 Passing):** `tests/test_api.py`, `tests/test_auth_dashboard_admin.py`, `tests/test_observability.py`, `tests/test_pdf.py`, `tests/test_pipeline.py`, `tests/test_verifier.py`
