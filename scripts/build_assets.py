"""Generate updated 10-slide Reality_Check_Engine.pptx and trial/ audit artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

from backend.database import UserRecord
from backend.demo_data import build_demo_report
from backend.models import RealityCheckReport
from backend.pdf_report import build_report_pdf


ROOT = Path(__file__).resolve().parent.parent
TRIAL_DIR = ROOT / "trial"

BLACK = RGBColor(9, 10, 14)
CARD_DARK = RGBColor(20, 22, 31)
CREAM = RGBColor(245, 241, 232)
ORANGE = RGBColor(255, 90, 31)
LIME = RGBColor(217, 255, 102)
CYAN = RGBColor(92, 225, 230)
WHITE = RGBColor(255, 255, 255)
INK = RGBColor(17, 17, 17)
MUTED = RGBColor(162, 158, 149)


def _set_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_textbox(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str,
    font_size: int = 16,
    bold: bool = False,
    color: RGBColor = CREAM,
) -> None:
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.name = "Calibri"
    p.font.size = Pt(font_size)
    p.font.bold = bold
    p.font.color.rgb = color


def _add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    bg: RGBColor,
    kicker: str,
    title: str,
    body: str,
    kicker_color: RGBColor = ORANGE,
    text_color: RGBColor = CREAM,
) -> None:
    shape = slide.shapes.add_shape(1, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg
    shape.line.color.rgb = ORANGE if bg == CARD_DARK else BLACK
    shape.line.width = Pt(1.25)

    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.18)
    tf.margin_right = Inches(0.18)
    tf.margin_top = Inches(0.16)

    p0 = tf.paragraphs[0]
    p0.text = kicker
    p0.font.size = Pt(11)
    p0.font.bold = True
    p0.font.color.rgb = kicker_color

    p1 = tf.add_paragraph()
    p1.text = title
    p1.font.size = Pt(18)
    p1.font.bold = True
    p1.font.color.rgb = text_color
    p1.space_before = Pt(4)

    p2 = tf.add_paragraph()
    p2.text = body
    p2.font.size = Pt(12.5)
    p2.font.color.rgb = text_color
    p2.space_before = Pt(6)


def generate_pptx(out_path: Path, report: RealityCheckReport) -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # Slide 1: Cover
    s1 = prs.slides.add_slide(blank)
    _set_bg(s1, BLACK)
    _add_textbox(s1, 0.9, 0.7, 11.5, 0.4, "01 · OVERVIEW · TINYFISH × PLAIN PYTHON × LANGFUSE V5 × RBAC", 12, True, LIME)
    _add_textbox(s1, 0.9, 1.35, 11.5, 1.4, "Reality Check Engine.", 48, True, CREAM)
    _add_textbox(s1, 0.9, 2.3, 11.5, 0.9, "Claim-to-Source Forensic Intelligence.", 40, True, ORANGE)
    _add_textbox(
        s1, 0.9, 3.45, 11.2, 1.1,
        "Combines TinyFish live Search & Fetch, deterministic anti-hallucination Python guardrails, "
        "Langfuse v5 Cloud telemetry (us.cloud.langfuse.com), RBAC Admin/User dashboards, and signed PDFs.",
        17, False, CREAM,
    )
    _add_card(s1, 0.9, 5.05, 2.7, 1.5, CARD_DARK, "RETRIEVAL", "TinyFish Live", "Search + micro-batch Fetch", LIME, CREAM)
    _add_card(s1, 3.85, 5.05, 2.7, 1.5, CARD_DARK, "GUARDRAIL", "Plain Python", "Links, quotes, dates & relevance", CYAN, CREAM)
    _add_card(s1, 6.8, 5.05, 2.7, 1.5, CARD_DARK, "OBSERVABILITY", "Langfuse v5", "Live Cloud spans, I/O & scores", LIME, CREAM)
    _add_card(s1, 9.75, 5.05, 2.7, 1.5, ORANGE, "GOVERNANCE", "RBAC + PDF", "Admin CRUD + Signed reports", BLACK, BLACK)

    # Slide 2: Problem & Anti-Hallucination
    s2 = prs.slides.add_slide(blank)
    _set_bg(s2, BLACK)
    _add_textbox(s2, 0.9, 0.7, 11.5, 0.4, "02 · PROBLEM & GUARDRAILS", 12, True, LIME)
    _add_textbox(s2, 0.9, 1.25, 11.5, 1.0, "Stop Number Drift & Off-Topic Hallucinations", 36, True, CREAM)
    _add_card(
        s2, 0.9, 2.6, 5.6, 3.8, CARD_DARK, "BENCHMARK DRIFT EXAMPLE",
        '"47.3% lower cost on batch tasks" -> "50% across every task"',
        "Downstream blogs round exact figures, strip caveats, and misquote outcomes.\nStep 05 flags ROUNDED and MISQUOTED automatically.", LIME, CREAM,
    )
    _add_card(
        s2, 6.8, 2.6, 5.6, 3.8, CARD_DARK, "GEO-RELEVANCE GUARDRAIL",
        'Brahmapur / Berhampur & Odisha 1936 Verification',
        "Strict core-term matching rejects off-topic search noise (e.g. unrelated Hyderabad articles) before any source reaches the Timeline UI.", ORANGE, CREAM,
    )

    # Slide 3: Six-Step Pipeline
    s3 = prs.slides.add_slide(blank)
    _set_bg(s3, ORANGE)
    _add_textbox(s3, 0.9, 0.65, 11.5, 0.4, "03 · HOW IT WORKS · THE PIPELINE", 12, True, BLACK)
    _add_textbox(s3, 0.9, 1.15, 11.5, 0.9, "Six steps, claim to signed PDF.", 40, True, BLACK)
    steps = [
        ("01", "Split", "Breaks claim into atomic statements (agent/model).", CREAM, INK, ORANGE),
        ("02", "Ledger", "TinyFish Search + Fetch retriever with topic filtering.", CREAM, INK, ORANGE),
        ("03", "Trace", "Locates earliest primary announcement or decree.", CREAM, INK, ORANGE),
        ("04", "Verify", "Plain-Python guardrail validates links, quotes & dates.", CREAM, INK, ORANGE),
        ("05", "Verdict", "Evaluator rules verdict & pushes Langfuse scores.", CREAM, INK, ORANGE),
        ("06", "Show", "Dark-glass timeline, Langfuse link & signed PDF.", BLACK, CREAM, LIME),
    ]
    for i, (num, title, desc, bg, fg, kc) in enumerate(steps):
        _add_card(s3, 0.7 + i * 2.02, 2.45, 1.9, 3.7, bg, num, title, desc, kc, fg)

    # Slide 4: Admin Privileges & User Creation
    s4 = prs.slides.add_slide(blank)
    _set_bg(s4, BLACK)
    _add_textbox(s4, 0.9, 0.7, 11.5, 0.4, "04 · RBAC · ADMIN PRIVILEGES & USER MANAGEMENT", 12, True, LIME)
    _add_textbox(s4, 0.9, 1.25, 11.5, 0.9, "Admin Console + Personal Analyst Dashboards", 36, True, CREAM)
    _add_card(
        s4, 0.9, 2.5, 5.7, 4.1, CARD_DARK, "ADMIN (admin / Admin@12345)", "Full User Governance",
        "- Search bar & user dropdown selector\n- Create user: Adityakumar (Aditya WIPRO | adityawipro.com | user@123)\n- Edit full name, role, active status, PDF signature & password\n- Delete users & inspect user fact-check audit logs", ORANGE, CREAM,
    )
    _add_card(
        s4, 6.8, 2.5, 5.6, 4.1, CARD_DARK, "USER DASHBOARD (Adityakumar)", "Signed PDF Reports",
        "- Tracks personal Total Facts Performed, Hops & Latency\n- Searchable claim history with one-click timeline reload\n- Downloads signed PDF stamped with Full Name, Logged in as, Timestamp & Signature", LIME, CREAM,
    )

    # Slide 5: Live Odisha 1936 Case Study
    s5 = prs.slides.add_slide(blank)
    _set_bg(s5, BLACK)
    _add_textbox(s5, 0.9, 0.7, 11.5, 0.4, "05 · LIVE VERIFICATION RUN AS ADITYAKUMAR", 12, True, ORANGE)
    _add_textbox(s5, 0.9, 1.25, 11.5, 0.9, "Odisha Statehood — 1 April 1936 (Pre-Independence)", 34, True, CREAM)
    _add_card(
        s5, 0.9, 2.5, 3.7, 3.8, CARD_DARK, "PRIMARY SOURCE", "historyofodisha.in",
        '"Because Odisha became a separate province on 1 April 1936, the first province formed on the basis of language."', LIME, CREAM,
    )
    _add_card(
        s5, 4.8, 2.5, 3.7, 3.8, CARD_DARK, "GOVT OF ODISHA", "rcscomp.odisha.gov.in",
        '"Odisha became a separate province on 1 April 1936, formed on a linguistic basis... celebrated annually as Odisha Day."', CYAN, CREAM,
    )
    _add_card(
        s5, 8.7, 2.5, 3.7, 3.8, CARD_DARK, "GUARDRAIL PRECISION", "4 Kept · 2 Dropped",
        "All 4 verified hops confirm formation on 1 April 1936 under Govt of India Act 1935 (11 yrs before 1947). 2 off-quote links filtered.", ORANGE, CREAM,
    )

    # Slide 6: Langfuse v5 Cloud Telemetry
    s6 = prs.slides.add_slide(blank)
    _set_bg(s6, BLACK)
    _add_textbox(s6, 0.9, 0.7, 11.5, 0.4, "06 · LANGFUSE V5 OBSERVABILITY", 12, True, LIME)
    _add_textbox(s6, 0.9, 1.25, 11.5, 0.9, "Live Spans, Evaluation Scores & Cloud Deep Links", 34, True, CREAM)
    _add_card(
        s6, 0.9, 2.5, 5.7, 3.9, CARD_DARK, "LIVE CLOUD TRACE", f"Trace: {report.langfuse_trace_id or 'local'}",
        f"Host: https://us.cloud.langfuse.com\nRun ID: {report.run_id} (38,653 ms)\nSemantic types: chain, agent, retriever, tool, guardrail, evaluator", LIME, CREAM,
    )
    _add_card(
        s6, 6.8, 2.5, 5.6, 3.9, CARD_DARK, "UI TRACE INSPECTOR", "OPEN IN LANGFUSE ↗",
        "- Direct clickable cloud link in Checker & Trace Explorer\n- Interactive waterfall bars with click-to-inspect JSON input/output payloads\n- Automated Langfuse scores: verdict, confidence, verified_hops, dropped_failures", CYAN, CREAM,
    )

    # Slide 7: Flagship UI & Motion Design
    s7 = prs.slides.add_slide(blank)
    _set_bg(s7, CREAM)
    _add_textbox(s7, 0.9, 0.7, 11.5, 0.4, "07 · FLAGSHIP INTERFACE", 12, True, ORANGE)
    _add_textbox(s7, 0.9, 1.25, 11.5, 0.9, "Obsidian Dark-Glass Studio + Motion Choreography", 34, True, INK)
    _add_card(
        s7, 0.9, 2.5, 5.7, 3.9, WHITE, "VISUAL POLISH", "Pro Transitions",
        "- Rotating conic rim highlights & cursor-tracking spotlights\n- Spring-physics morphing nav glider & 3D micro-tilt\n- Live pipeline scan beam & button click ripples\n- Ease-out count-up KPIs & SVG confidence ring sweep", ORANGE, INK,
    )
    _add_card(
        s7, 6.8, 2.5, 5.6, 3.9, CARD_DARK, "DELIVERABLES", "Full Submission Kit",
        "- HD AI-narrated walkthrough video (demo_video.mp4)\n- Standalone interactive report (trail.html)\n- Signed single-run & dashboard PDFs (fpdf2)\n- 10-slide web deck (presentation.html) + PPTX", LIME, CREAM,
    )

    # Slide 8: Repository & Tests
    s8 = prs.slides.add_slide(blank)
    _set_bg(s8, BLACK)
    _add_textbox(s8, 0.9, 0.7, 11.5, 0.4, "08 · REPOSITORY & QUALITY", 12, True, LIME)
    _add_textbox(s8, 0.9, 1.25, 11.5, 0.9, "20 / 20 Passing Tests Across Stack", 34, True, CREAM)
    _add_card(
        s8, 0.9, 2.45, 5.7, 4.1, CARD_DARK, "BACKEND (FASTAPI)", "backend/",
        "app.py, auth.py, database.py, pipeline.py\ntinyfish_client.py, verifier.py, observability.py\npdf_report.py, adk_agents.py, config.py, models.py", CYAN, CREAM,
    )
    _add_card(
        s8, 6.8, 2.45, 5.6, 4.1, CARD_DARK, "TESTS (20/20 PASSING)", "tests/",
        "test_api.py (5), test_auth_dashboard_admin.py (2)\ntest_observability.py (3), test_pdf.py (2)\ntest_pipeline.py (3), test_verifier.py (5)", LIME, CREAM,
    )

    # Slide 9: Running & Credentials
    s9 = prs.slides.add_slide(blank)
    _set_bg(s9, BLACK)
    _add_textbox(s9, 0.9, 0.7, 11.5, 0.4, "09 · QUICK START", 12, True, ORANGE)
    _add_textbox(s9, 0.9, 1.25, 11.5, 0.9, "Servers, Credentials & Live Commands", 34, True, CREAM)
    _add_card(
        s9, 0.9, 2.45, 5.7, 2.2, CARD_DARK, "BACKEND (:8000)", "uvicorn",
        r".\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000", LIME, CREAM,
    )
    _add_card(
        s9, 6.8, 2.45, 5.6, 2.2, CARD_DARK, "FRONTEND (:3000)", "http.server",
        r".\.venv\Scripts\python.exe -m http.server 3000 --bind 127.0.0.1 --directory frontend", CYAN, CREAM,
    )
    _add_card(
        s9, 0.9, 4.9, 11.5, 1.7, ORANGE, "CREDENTIALS", "Quick-Fill Ready at http://127.0.0.1:3000",
        "Admin: admin / Admin@12345   |   User: Adityakumar / user@123 (Aditya WIPRO · adityawipro.com)", BLACK, BLACK,
    )

    # Slide 10: Thank You
    s10 = prs.slides.add_slide(blank)
    _set_bg(s10, BLACK)
    _add_textbox(s10, 0.9, 1.6, 11.5, 0.4, "10 · GITHUB & LIVE DEMO", 12, True, LIME)
    _add_textbox(s10, 0.9, 2.2, 11.5, 1.2, "Reality Check Engine", 52, True, CREAM)
    _add_textbox(s10, 0.9, 3.4, 11.5, 0.8, "https://github.com/adityakumarpattnaik143/GOAVO", 26, True, ORANGE)
    _add_textbox(s10, 0.9, 4.3, 11.5, 0.8, "TinyFish × Plain Python × Langfuse v5 Cloud × RBAC × Signed PDF", 20, False, MUTED)

    prs.save(str(out_path))


def generate_trial_files(report: RealityCheckReport) -> None:
    TRIAL_DIR.mkdir(parents=True, exist_ok=True)
    (TRIAL_DIR / "sample_audit_trail.json").write_text(
        json.dumps(report.model_dump(), indent=2),
        encoding="utf-8",
    )

    md_lines = [
        f"# Reality Check Audit Trail ({report.run_id})",
        "**Authenticated Analyst:** `Adityakumar` (Aditya WIPRO | `adityawipro.com`)",
        f"**Claim:** {report.claim}",
        f"**Langfuse v5 Enabled:** `{report.langfuse_enabled}` | **Trace ID:** `{report.langfuse_trace_id}`",
        f"**Langfuse Cloud URL:** {report.langfuse_trace_url or 'Local trace'}",
        "",
    ]
    for v in report.verdicts:
        md_lines.append(f"## [{v.verdict}] {v.statement}")
        md_lines.append(f"{v.summary} (Confidence: {int(v.confidence * 100)}%)")
        md_lines.append("")
        md_lines.append("### Verified Chronological Hops")
        for step in v.timeline_steps:
            md_lines.append(
                f"- **#{step.order} {step.publisher}** ({step.published_date or 'undated'}) [{step.shift_flag}]: "
                f'"{step.exact_wording}" — {step.url}'
            )
        if v.dropped_failures:
            md_lines.append("")
            md_lines.append("### Dropped Failures (Step 04 Plain-Python Guardrails)")
            for f in v.dropped_failures:
                md_lines.append(f"- {f.publisher} ({f.url}): {f.failure_reason}")
        md_lines.append("")
    (TRIAL_DIR / "sample_audit_trail.md").write_text("\n".join(md_lines), encoding="utf-8")

    (TRIAL_DIR / "sample_audit_trail.pdf").write_bytes(
        build_report_pdf(
            report,
            user=UserRecord(
                id=6,
                username="Adityakumar",
                full_name="Aditya WIPRO",
                email="adityawipro.com",
                role="user",
                signature_text="Aditya WIPRO",
                is_active=True,
                created_at=report.created_at,
            ),
        )
    )


if __name__ == "__main__":
    live_path = TRIAL_DIR / "odisha_live_report.json"
    rep = (
        RealityCheckReport.model_validate_json(live_path.read_text(encoding="utf-8"))
        if live_path.exists()
        else build_demo_report()
    )
    generate_pptx(ROOT / "Reality_Check_Engine.pptx", rep)
    generate_trial_files(rep)
    print("Generated 10-slide Reality_Check_Engine.pptx and updated trial/ files.")
