# Reality Check Engine — Project Documentation

**Paste any claim. Trace it to the source.**

Reality Check Engine is a full-stack forensic verification web app that breaks a pasted headline or claim into atomic statements, collects repeating web coverage with **TinyFish Search & Fetch**, traces back to the earliest primary record, validates live links/quotes/dates in **Plain Python**, rules wording drift (`MATCHES`, `ROUNDED`, `CHANGED`, `MISQUOTED`, `NO SOURCE FOUND`), and exports downloadable **PDF**, **Markdown**, and **JSON** audit trails.

---

## Six-Step Pipeline

| Step | Stage | Engine | Purpose |
| :--- | :--- | :--- | :--- |
| **01** | **Split** | Python (`split_claim_simple`) or Google ADK (`gemini-3.8-flash`) | Splits the pasted claim into atomic checkable statements with numbers, dates, and entities. |
| **02** | **Ledger** | TinyFish Search (`GET /v1/search`) + Fetch (`POST /v1/fetch`) | Collects repeating articles (`publisher`, `published_date`, `exact_wording`, `url`). |
| **03** | **Trace** | TinyFish Primary-Source Search + Fetch | Locates the earliest primary announcement, paper, or official page and builds the citation chain. |
| **04** | **Verify** | Plain Python (`backend/verifier.py`) | Checks live HTTP status (`< 400`), word-for-word quote existence, and chronological date order; drops failures. |
| **05** | **Verdict** | Python (`rule_verdict_simple`) or Google ADK (`gemini-3.8-flash`) | Rules `MATCHES`, `ROUNDED`, `CHANGED`, `MISQUOTED`, or `NO_SOURCE_FOUND` with diff notes. |
| **06** | **Show** | Timeline UI + `fpdf2` + Langfuse / Span Waterfall | Renders citation flow graph, inline word-drift diff, downloadable `.pdf`/`.md`/`.json`, and span timings. |

---

## API Endpoints (`backend/app.py`)

- `GET /api/health` — Returns readiness (`tinyfish_configured`, `gemini_configured`, `langfuse_configured`).
- `POST /api/check` — Runs the 6-step pipeline and returns `RealityCheckReport` JSON.
- `POST /api/check/stream` — Streams real-time SSE events (`step_started`, `step_completed`, `log`, `report`, `error`).
- `POST /api/demo` — Returns a deterministic demo report illustrating `ROUNDED`, `MISQUOTED`, and a dropped HTTP 404 mirror.
- `POST /api/report/pdf` — Renders a `RealityCheckReport` into a downloadable `.pdf` attachment (`application/pdf`).
- `GET /` & `GET /presentation.html` — Serves the Timeline UI and interactive HTML slide deck.

---

## Key Project Files

- **Backend**: [app.py](backend/app.py), [pipeline.py](backend/pipeline.py), [tinyfish_client.py](backend/tinyfish_client.py), [adk_agents.py](backend/adk_agents.py), [verifier.py](backend/verifier.py), [pdf_report.py](backend/pdf_report.py), [observability.py](backend/observability.py), [models.py](backend/models.py)
- **Frontend**: [index.html](frontend/index.html), [styles.css](frontend/styles.css), [app.js](frontend/app.js), [presentation.html](frontend/presentation.html)
- **Presentations & Docs**: [Reality_Check_Engine.pptx](Reality_Check_Engine.pptx), [EXECUTION_GUIDE.md](EXECUTION_GUIDE.md), [STEPS_TO_DO.md](STEPS_TO_DO.md), [README.md](README.md)
- **Trial Files**: `trial/trial_claims.txt`, `trial/sample_audit_trail.json`, `trial/sample_audit_trail.md`, `trial/sample_audit_trail.pdf`
- **Tests**: `tests/test_api.py`, `tests/test_pdf.py`, `tests/test_pipeline.py`, `tests/test_verifier.py`
