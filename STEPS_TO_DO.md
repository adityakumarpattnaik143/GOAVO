# Steps To Do — Reality Check Engine Checklist

Use this checklist to set up, start, test, and export reports from the Reality Check Engine.

## 1. Environment & Dependencies
- [ ] Open PowerShell in `c:\Users\DELL\Downloads\GOAVO`
- [ ] Confirm `.venv` exists (or create it: `python -m venv .venv`)
- [ ] Install dependencies if needed:
  ```powershell
  .\.venv\Scripts\python.exe -m pip install -r requirements.txt
  ```
- [ ] Verify `.env` has `TINYFISH_API_KEY` set (`GEMINI_API_KEY` and `LANGFUSE_*` are optional)

## 2. Run Automated Tests
- [ ] Run pytest to verify all checks pass:
  ```powershell
  .\.venv\Scripts\pytest.exe -v
  ```

## 3. Start Backend & Frontend in Separate Terminals
- [ ] **Terminal 1 (Backend on port 8000)**:
  ```powershell
  cd c:\Users\DELL\Downloads\GOAVO
  .\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
  ```
- [ ] **Terminal 2 (Frontend on port 3000)**:
  ```powershell
  cd c:\Users\DELL\Downloads\GOAVO
  .\.venv\Scripts\python.exe -m http.server 3000 --bind 127.0.0.1 --directory frontend
  ```

## 4. Test With Trial Claims & Download PDF
- [ ] Open **http://127.0.0.1:3000** in your browser
- [ ] Check the top bar shows `TINYFISH: READY` and `ENGINE: TINYFISH LIVE`
- [ ] Click **Demo Mode** once to see the 6-step timeline + auto-generated PDF download
- [ ] Copy any claim from `trial/trial_claims.txt` (or click a **Quick Try** chip) and click **Trace Claim (TinyFish)**
- [ ] Review the generated PDF (`reality-check-<run_id>.pdf`), Citation Flow Graph, Word-Drift Timeline, Dropped Failures, and Span Waterfall
- [ ] Optionally export **MD** or **JSON** from the toolbar

## 5. Review Presentation & Trial Artifacts
- [ ] Open PowerPoint deck: `Reality_Check_Engine.pptx`
- [ ] Open web slide deck: **http://127.0.0.1:3000/presentation.html**
- [ ] Inspect sample outputs in `trial/`:
  - `trial/trial_claims.txt`
  - `trial/sample_audit_trail.json`
  - `trial/sample_audit_trail.md`
  - `trial/sample_audit_trail.pdf`
