# Step-by-Step Execution Guide — Reality Check Engine

Follow these steps in Windows PowerShell from the project root (`c:\Users\DELL\Downloads\GOAVO`).

---

## Step 1: Verify Python Environment & Dependencies

If `.venv` does not exist yet, create it and install all packages:

```powershell
cd c:\Users\DELL\Downloads\GOAVO
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## Step 2: Check `.env` Configuration

Open `.env` and confirm your TinyFish API key is set:

```env
TINYFISH_API_KEY=your_tinyfish_api_key
TINYFISH_BASE_URL=https://agent.tinyfish.ai

# Optional: add these only if you want Gemini ADK or remote Langfuse tracing
GEMINI_API_KEY=
GOOGLE_API_KEY=
GEMINI_MODEL=gemini-3.8-flash
LANGFUSE_PUBLIC_KEY=
LANGFUSE_SECRET_KEY=
LANGFUSE_HOST=https://cloud.langfuse.com
```

- **TinyFish-only live mode** works out of the box using only `TINYFISH_API_KEY`.
- Adding `GEMINI_API_KEY` automatically upgrades Steps `01 Split` and `05 Verdict` to Google ADK (`gemini-3.8-flash`).

---

## Step 3: Run the Automated Test Suite

```powershell
.\.venv\Scripts\pytest.exe -v
```

Expected output: **11+ passed** covering Plain-Python quote/link/date verification, FastAPI endpoints, SSE streaming, and the 6-step TinyFish-only pipeline.

---

## Step 4: Start Backend & Frontend in Separate Terminals

### Terminal 1 — Start the FastAPI Backend (`127.0.0.1:8000`)

```powershell
cd c:\Users\DELL\Downloads\GOAVO
.\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

Wait until you see:
`Uvicorn running on http://127.0.0.1:8000`

### Terminal 2 — Start the Frontend Static Server (`127.0.0.1:3000`)

```powershell
cd c:\Users\DELL\Downloads\GOAVO
.\.venv\Scripts\python.exe -m http.server 3000 --bind 127.0.0.1 --directory frontend
```

*(Alternative: you can also open `http://127.0.0.1:8000` directly because FastAPI mounts the frontend as well.)*

---

## Step 5: Use the Reality Check Engine UI

1. Open **http://127.0.0.1:3000** in your browser.
2. Confirm the top status bar shows **`TINYFISH: READY`** and **`ENGINE: TINYFISH LIVE`**.
3. Pick one of the **Quick Try** preset chips or paste any claim/headline into the input box.
4. Choose **Demo Mode** (instant deterministic preview showing `ROUNDED` + `MISQUOTED` + a dropped 404 mirror) or **Trace Claim (TinyFish)** (runs live TinyFish Search + Fetch + Plain-Python verification).
5. Inspect the results:
   - **KPI Strip**: Statements, Verified Hops, Dropped Failures, Pipeline Latency.
   - **Citation Flow Graph**: Chronological `PRIMARY -> HOP #2 -> ...` strip.
   - **Word-Drift Timeline**: Highlights introduced words and shifted numbers inline.
   - **Dropped Failures**: Shows links rejected by Plain Python (404s, missing quotes, or out-of-order dates).
   - **Span Waterfall**: Visualizes execution time per step/tool call.
   - **PDF Report + Export**: Automatically generates a downloadable `.pdf` verification report after each check (**AUTO-SAVE PDF** is enabled by default, plus **Download PDF**, **Export MD**, and **Export JSON** buttons).

---

## Step 6: Open the Presentation Slide Deck

- Click **SLIDE DECK ↗** in the app's top navigation bar, or open:
  **http://127.0.0.1:3000/presentation.html**
- Use **Left / Right Arrow keys** or **Space** to advance through the 8 slides, or click **PRINT / PDF** to save a PDF copy.

---

## Step 7: Stop the Servers

Press `Ctrl + C` in **Terminal 1** and **Terminal 2** when finished.

---

## Troubleshooting

- **Port already in use (`8000` or `3000`)**: Stop any prior `uvicorn` / `http.server` process or change `--port 8001` (note: `frontend/app.js` targets port `8000` when served from another port).
- **Backend changes not appearing**: Restart Terminal 1 (`Ctrl + C`, then re-run `uvicorn`) or add `--reload` for development.
- **TinyFish request error**: Confirm `TINYFISH_API_KEY` in `.env` is valid and the terminal has outbound HTTPS access to `https://agent.tinyfish.ai`.
