# Reality Check Engine

Trace any pasted claim back through repeating coverage to its earliest primary source, verify quotes/links/dates in plain Python, and render a Timeline UI with change flags (`MATCHES`, `ROUNDED`, `CHANGED`, `MISQUOTED`, `NO SOURCE FOUND`).

## Six-Step Pipeline

1. **01 Split** — Google ADK (`LlmAgent`, `gemini-3.8-flash`) splits the claim into checkable statements.
2. **02 Ledger** — TinySet (`/v1/datasets`) builds a repeat ledger (`publisher`, `published_date`, `exact_wording`, `url`).
3. **03 Trace** — TinyResearch (`/v1/automation/run-research-async`) follows citations to the earliest primary source.
4. **04 Verify** — Plain Python (`backend/verifier.py`) checks that each link is live (`HTTP < 400`), the quote exists word-for-word on the page, and dates are chronologically ordered. Failures are dropped.
5. **05 Verdict** — Google ADK rules `MATCHES`, `ROUNDED`, `CHANGED`, `MISQUOTED`, or `NO_SOURCE_FOUND`.
6. **06 Show** — Timeline UI with change flags and Langfuse model/tool span traces.

## Setup

1. Review `.env` (`TINYFISH_API_KEY` is pre-filled; add `GEMINI_API_KEY` and optional `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY`):
   ```env
   TINYFISH_API_KEY=...
   GEMINI_API_KEY=your_gemini_api_key
   ```
2. Start the server:
   ```powershell
   .\.venv\Scripts\uvicorn.exe backend.app:app --reload --port 8000
   ```
3. Open `http://127.0.0.1:8000`. Use **Run Demo Timeline** anytime to preview the UI, or **Trace Claim (Live)** once `GEMINI_API_KEY` is set.

## Tests

```powershell
.\.venv\Scripts\pytest.exe
```
"# GOAVO" 
