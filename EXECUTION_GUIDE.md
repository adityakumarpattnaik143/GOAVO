# Step-by-Step Execution Guide — Reality Check Engine

Follow these steps in Windows PowerShell from the project root (`c:\Users\DELL\Downloads\GOAVO`).

---

## Step 1: Verify Python Environment & Dependencies

```powershell
cd c:\Users\DELL\Downloads\GOAVO
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## Step 2: Check `.env` Configuration

Confirm your `.env` contains `TINYFISH_API_KEY` and optional Langfuse v5 / Gemini credentials:

```env
TINYFISH_API_KEY=your_tinyfish_api_key
TINYFISH_BASE_URL=https://agent.tinyfish.ai

# Langfuse v5 Cloud Telemetry
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_BASE_URL="https://us.cloud.langfuse.com"

# Optional Gemini ADK upgrade
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.8-flash
```

---

## Step 3: Run the Automated Test Suite

```powershell
.\.venv\Scripts\pytest.exe -v
```

Expected output: **20 passed** covering REST/SSE endpoints, Auth/Dashboard/Admin RBAC, Langfuse v5 observation spans & scores, Plain-Python quote/link/date/relevance guardrails, TinyFish micro-batch pipeline, and signed PDF export.

---

## Step 4: Start Backend & Frontend Servers

### Terminal 1 — FastAPI Backend (`127.0.0.1:8000`)
```powershell
cd c:\Users\DELL\Downloads\GOAVO
.\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

### Terminal 2 — Frontend Static Server (`127.0.0.1:3000`)
```powershell
cd c:\Users\DELL\Downloads\GOAVO
.\.venv\Scripts\python.exe -m http.server 3000 --bind 127.0.0.1 --directory frontend
```

---

## Step 5: Admin Privileges & Analyst Walkthrough

1. Open **http://127.0.0.1:3000** and confirm top pills show **`TINYFISH: READY`** and **`LANGFUSE: CONNECTED`**.
2. **Admin Login (`admin` / `Admin@12345`):**
   - Open **Admin Console** to search or select users from the dropdown, create new users (e.g., `Adityakumar` / `Aditya WIPRO` / `adityawipro.com` / `user@123`), edit user details/roles, or audit any user's saved fact checks.
3. **User Login (`Adityakumar` / `user@123`):**
   - Click the **Odisha 1936 Statehood** quick-try chip (or paste: *"Odisha state formed on 1st april 1936 , and became first indian state based on langauage before independence."*) and click **Trace Claim (TinyFish)**.
   - Review the **SVG Confidence Ring**, **Citation Flow Graph**, **Word-Drift Timeline**, **Dropped Failures**, **Span Waterfall I/O Inspector**, and click **OPEN IN LANGFUSE ↗** to open the live trace on `https://us.cloud.langfuse.com`.
4. **Personal Dashboard & Signed PDF:**
   - Open **My Dashboard** to verify fact counts and click **Download Signed List PDF** (`Aditya WIPRO` signature, timestamp, and `Logged in as Adityakumar`).

---

## Step 6: Review Presentation, Standalone Trail & Demo Video

- **Interactive 10-Slide Deck:** `http://127.0.0.1:3000/presentation.html`
- **Offline Trail File:** `trail.html` (pre-loaded with the live Odisha 1936 trace)
- **PowerPoint Deck:** `Reality_Check_Engine.pptx`
- **HD Narrated Video:** `demo_video.mp4`
