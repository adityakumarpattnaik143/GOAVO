# Reality Check Engine

**Paste any claim. Trace it to the source.**

Reality Check Engine is a full-stack forensic web-verification studio powered by **TinyFish Search & Fetch**, **Plain-Python anti-hallucination verification**, **Langfuse v5 Cloud telemetry**, and **Role-Based Access Control (Admin & Analyst Dashboards)** with signed PDF audit dossiers.

---

## Six-Step Pipeline & Langfuse v5 Telemetry

| Step | Stage | Langfuse v5 `as_type` | What Happens |
| :--- | :--- | :--- | :--- |
| **00** | **Pipeline** | `chain` | Root trace (`user_id`, `session_id`, tags, `get_trace_url`, evaluation scores). |
| **01** | **Split** | `agent` / `generation` | Breaks pasted claim into atomic checkable statements (Simple Python or Google ADK). |
| **02** | **Ledger** | `retriever` | TinyFish `GET /v1/search` + `POST /v1/fetch` gathers repeating coverage with core-term filtering. |
| **03** | **Trace** | `tool` | Traces earliest authoritative primary record or official decree. |
| **04** | **Verify** | `guardrail` | Plain Python (`backend/verifier.py`) checks live HTTP (`< 400`), exact quote match, entity relevance, and chronological date order; drops failures. |
| **05** | **Verdict** | `evaluator` | Rules `MATCHES`, `ROUNDED`, `CHANGED`, `MISQUOTED`, or `NO_SOURCE_FOUND` + records Langfuse scores (`verdict`, `confidence`, `verified_hops`, `dropped_failures`). |
| **06** | **Show** | `chain` | Renders obsidian dark-glass diff timeline, SVG confidence ring, span I/O inspector, Langfuse deep link, and signed PDF export. |

---

## Live Case Study — Odisha State Formation (Run as `Adityakumar`)

- **Authenticated Analyst:** `Adityakumar` (**Aditya WIPRO**, `adityawipro.com`) — provisioned via Admin Console (`admin` / `Admin@12345`)
- **Claim Tested:** *"Odisha state formed on 1st april 1936 , and became first indian state based on langauage before independence."*
- **Run ID:** `afe08677e9fd` · **Total Pipeline Latency:** `38,653.04 ms`
- **Langfuse v5 Cloud Trace:** `c7d762ed8893682235a41192b370f911` (`https://us.cloud.langfuse.com/project/cmxc1l9ff02bhad0ev116kp8y/traces/c7d762ed8893682235a41192b370f911`)
- **Verified Primary & Corroborating Sources (`4 kept`, `2 dropped`, `0 off-topic hallucinations`):**
  1. **`historyofodisha.in`** (`2024-02-28`, Primary): *"Because Odisha became a separate province on 1 April 1936, the first province formed on the basis of language."*
  2. **`indiastatestory.in`** (`2024-10-14`): *"Odisha was officially formed on April 1, 1936, by unifying the Odia-speaking districts of the Madras Presidency, the Central Provinces, and the Bihar and Orissa regions."*
  3. **`impriindia.com`** (`2025-04-04`): *"Utkala Dibasa, also known as Odisha Foundation Day, is celebrated annually on April 1st to mark the formation of the state of Odisha in 1936."*
  4. **`rcscomp.odisha.gov.in`** (Official Odisha Govt Record): *"Odisha became a separate province on 1 April 1936, formed on a linguistic basis by reorganizing areas from the Bihar & Orissa Province, the Madras Presidency and the Central Provinces, an event now celebrated annually as Odisha Day."*
- **Historical Context Verified:** Constituted under the Government of India Act 1935 on **1 April 1936** (*Utkal Dibas* / Odisha Day), Odisha became the **first separate province formed on a linguistic basis** in British India—11 years before India's independence in 1947.

---

## Setup & Execution

1. Configure `.env` (`TINYFISH_API_KEY` + optional `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_BASE_URL="https://us.cloud.langfuse.com"` and `GEMINI_API_KEY`).
2. Start Backend (`:8000`) & Frontend (`:3000`):
   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
   .\.venv\Scripts\python.exe -m http.server 3000 --bind 127.0.0.1 --directory frontend
   ```
3. Open **`http://127.0.0.1:3000`** (see [CREDENTIALS.md](CREDENTIALS.md) for `admin` and `Adityakumar` sign-in details).

## Tests

```powershell
.\.venv\Scripts\pytest.exe -v
```

All **20/20** tests pass (REST/SSE API, RBAC Auth/Dashboard/Admin CRUD, Langfuse v5 tracer + scores, PDF generation, TinyFish pipeline, and anti-hallucination relevance verifier).
