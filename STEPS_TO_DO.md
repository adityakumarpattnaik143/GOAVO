# Steps To Do — Reality Check Engine Checklist

## 1. Environment & Dependencies
- [x] `.venv` installed (`requirements.txt` including `langfuse==5.3.0`, `fpdf2`, `edge-tts`, `python-pptx`, `fastapi`)
- [x] `.env` configured with `TINYFISH_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, and `LANGFUSE_BASE_URL="https://us.cloud.langfuse.com"`

## 2. Automated Tests
- [x] Run `.\.venv\Scripts\pytest.exe -v` (**20 / 20 passed**)

## 3. Servers Running
- [x] Backend FastAPI (`127.0.0.1:8000`): `.\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000`
- [x] Frontend UI (`127.0.0.1:3000`): `.\.venv\Scripts\python.exe -m http.server 3000 --bind 127.0.0.1 --directory frontend`

## 4. Admin & User Walkthrough
- [x] Sign in as **`admin`** (`Admin@12345`) to inspect Admin Console privileges (create/edit/search/dropdown/delete users & view user audit checks)
- [x] Provisioned user **`Adityakumar`** (`Aditya WIPRO`, `adityawipro.com`, password `user@123`)
- [x] Run live TinyFish + Langfuse v5 trace on *"Odisha state formed on 1st april 1936 , and became first indian state based on langauage before independence."*
- [x] Inspect Langfuse Cloud trace (`https://us.cloud.langfuse.com`) via **OPEN IN LANGFUSE ↗** and click waterfall spans to inspect JSON inputs/outputs
- [x] Download Signed PDF from **My Dashboard** (`Aditya WIPRO` signature + timestamp + `Logged in as Adityakumar`)

## 5. Review All Deliverables
- [x] Obsidian Dark-Glass Web Studio: `http://127.0.0.1:3000`
- [x] Interactive 10-Slide Deck: `http://127.0.0.1:3000/presentation.html`
- [x] PowerPoint Deck: `Reality_Check_Engine.pptx`
- [x] Standalone HTML Trail: `trail.html`
- [x] Narrated 1080p Demo Video: `demo_video.mp4`
- [x] Trial JSON/MD/PDF reports in `trial/`
