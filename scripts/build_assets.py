"""Generate Reality_Check_Engine.pptx and trial/ sample audit trail artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

from backend.demo_data import build_demo_report
from backend.pdf_report import build_report_pdf


ROOT = Path(__file__).resolve().parent.parent
TRIAL_DIR = ROOT / "trial"

BLACK = RGBColor(11, 11, 13)
CREAM = RGBColor(244, 239, 230)
ORANGE = RGBColor(255, 90, 31)
LIME = RGBColor(231, 255, 122)
WHITE = RGBColor(255, 255, 255)
INK = RGBColor(17, 17, 17)
MUTED = RGBColor(100, 96, 88)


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
    color: RGBColor = INK,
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
    text_color: RGBColor = INK,
) -> None:
    shape = slide.shapes.add_shape(1, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg
    shape.line.color.rgb = BLACK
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


def generate_pptx(out_path: Path) -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # Slide 1: Cover
    s1 = prs.slides.add_slide(blank)
    _set_bg(s1, BLACK)
    _add_textbox(s1, 0.9, 0.7, 11.5, 0.4, "01 · OVERVIEW · TINYFISH × PLAIN PYTHON × ADK", 12, True, LIME)
    _add_textbox(s1, 0.9, 1.4, 11.5, 1.5, "Reality Check Engine.", 48, True, CREAM)
    _add_textbox(s1, 0.9, 2.35, 11.5, 1.0, "Paste any claim. Trace it to the source.", 42, True, ORANGE)
    _add_textbox(
        s1,
        0.9,
        3.55,
        10.8,
        1.2,
        "Traces repeating headlines back to the earliest primary record via TinyFish Search & Fetch, "
        "runs deterministic Plain-Python quote/link/date checks, flags wording drift, and exports PDF/MD/JSON.",
        18,
        False,
        CREAM,
    )
    _add_card(s1, 0.9, 5.15, 2.7, 1.35, CREAM, "LIVE ENGINE", "TinyFish First", "Runs with TINYFISH_API_KEY only")
    _add_card(s1, 3.85, 5.15, 2.7, 1.35, CREAM, "GUARDRAIL", "Plain Python", "Zero-LLM quote, link & date checks")
    _add_card(s1, 6.8, 5.15, 2.7, 1.35, CREAM, "OUTPUT", "Timeline + PDF", "Auto-generated downloadable PDF")
    _add_card(s1, 9.75, 5.15, 2.7, 1.35, ORANGE, "OPTIONAL", "ADK + Langfuse", "Drop in keys for Gemini 3.8 Flash", BLACK, BLACK)

    # Slide 2: Problem Statement
    s2 = prs.slides.add_slide(blank)
    _set_bg(s2, CREAM)
    _add_textbox(s2, 0.9, 0.7, 11.5, 0.4, "02 · PROBLEM STATEMENT", 12, True, ORANGE)
    _add_textbox(s2, 0.9, 1.25, 11.5, 1.1, "Why Claims Drift Across Coverage", 38, True, INK)
    _add_textbox(
        s2,
        0.9,
        2.25,
        11.2,
        0.8,
        "As stories are re-reported across blogs and social threads, exact numbers get rounded, "
        "narrow scopes disappear, and explicit caveats get flipped.",
        17,
        False,
        MUTED,
    )
    _add_card(
        s2, 0.9, 3.3, 5.6, 2.9, BLACK, "PRIMARY SOURCE (NOV 25)",
        '"Up to 47.3% lower cost on batch-cached coding tasks; unsupported claims still occur."',
        "Narrow scope, exact decimal metric, explicit safety caveat.", LIME, CREAM,
    )
    _add_card(
        s2, 6.8, 3.3, 5.6, 2.9, WHITE, "DOWNSTREAM HEADLINE (NOV 28-29)",
        '"Cut inference costs by 50% across every task and eliminated hallucinations."',
        "Flagged automatically as ROUNDED (47.3% -> 50%) and MISQUOTED (caveat inverted).", ORANGE, INK,
    )

    # Slide 3: Six-Step Pipeline
    s3 = prs.slides.add_slide(blank)
    _set_bg(s3, ORANGE)
    _add_textbox(s3, 0.9, 0.65, 11.5, 0.4, "03 · HOW IT WORKS · THE PIPELINE", 12, True, BLACK)
    _add_textbox(s3, 0.9, 1.15, 11.5, 0.9, "Six steps, claim to verdict.", 40, True, BLACK)
    steps = [
        ("01", "Split", "Breaks the pasted claim into atomic checkable statements.", CREAM, INK, ORANGE),
        ("02", "Ledger", "TinyFish Search + Fetch gathers repeating coverage.", CREAM, INK, ORANGE),
        ("03", "Trace", "Locates the earliest primary announcement, paper, or repo.", CREAM, INK, ORANGE),
        ("04", "Verify", "Plain Python checks live links, exact quotes & date order.", CREAM, INK, ORANGE),
        ("05", "Verdict", "Rules Matches, Rounded, Changed, Misquoted, or None.", CREAM, INK, ORANGE),
        ("06", "Show", "Timeline UI, PDF report export, and span waterfall.", BLACK, CREAM, LIME),
    ]
    for i, (num, title, desc, bg, fg, kc) in enumerate(steps):
        _add_card(s3, 0.7 + i * 2.02, 2.45, 1.9, 3.7, bg, num, title, desc, kc, fg)

    # Slide 4: TinyFish-First Architecture
    s4 = prs.slides.add_slide(blank)
    _set_bg(s4, CREAM)
    _add_textbox(s4, 0.9, 0.7, 11.5, 0.4, "04 · TINYFISH-FIRST ENGINE", 12, True, ORANGE)
    _add_textbox(s4, 0.9, 1.25, 11.5, 0.9, "Fast, Zero-Credit Live Web Intelligence", 36, True, INK)
    _add_card(
        s4, 0.9, 2.5, 3.7, 3.6, WHITE, "GET /v1/search", "TinyFish Search",
        "Surfaces repeating articles and official primary source candidates in 1-3 seconds.",
    )
    _add_card(
        s4, 4.8, 2.5, 3.7, 3.6, WHITE, "POST /v1/fetch", "Batch Fetch",
        "Renders up to 10 URLs in parallel into clean markdown for quote & date extraction.",
    )
    _add_card(
        s4, 8.7, 2.5, 3.7, 3.6, BLACK, "OPTIONAL ADK", "Gemini 3.8 Flash",
        "Works out-of-the-box with TINYFISH_API_KEY only; add GEMINI_API_KEY anytime for ADK.", LIME, CREAM,
    )

    # Slide 5: Step 04 Plain-Python Verification
    s5 = prs.slides.add_slide(blank)
    _set_bg(s5, BLACK)
    _add_textbox(s5, 0.9, 0.7, 11.5, 0.4, "05 · DETERMINISTIC GUARDRAILS", 12, True, LIME)
    _add_textbox(s5, 0.9, 1.25, 11.5, 0.9, "Plain-Python Verification Drops Failures", 36, True, CREAM)
    _add_card(s5, 0.9, 2.6, 3.7, 3.4, CREAM, "CHECK 01", "Live Links", "Rejects HTTP 404/5xx or unreachable mirrors.")
    _add_card(s5, 4.8, 2.6, 3.7, 3.4, CREAM, "CHECK 02", "Word-for-Word Quote", "Normalizes typography & HTML; verifies quote exists.")
    _add_card(s5, 8.7, 2.6, 3.7, 3.4, CREAM, "CHECK 03", "Chronological Order", "Drops repeat articles dated earlier than primary source.")

    # Slide 6: Timeline UI & Downloadable PDF
    s6 = prs.slides.add_slide(blank)
    _set_bg(s6, CREAM)
    _add_textbox(s6, 0.9, 0.7, 11.5, 0.4, "06 · TIMELINE UI & EXPORTS", 12, True, ORANGE)
    _add_textbox(s6, 0.9, 1.25, 11.5, 0.9, "Interactive Diff Timeline + Auto-PDF Report", 36, True, INK)
    _add_card(
        s6, 0.9, 2.45, 5.7, 3.8, WHITE, "COMMAND-CENTER UI", "Visual Forensics",
        "- Live 6-step SSE progress bar & logs\n"
        "- Primary -> Hop horizontal citation flow graph\n"
        "- Inline word-by-word & numeric drift highlighting\n"
        "- Execution span waterfall & Langfuse support",
    )
    _add_card(
        s6, 6.8, 2.45, 5.6, 3.8, BLACK, "POST /api/report/pdf", "Instant PDF Download",
        "- Auto-generates PDF via fpdf2 after every fact check\n"
        "- Includes verdicts, exact quotes, clickable URLs & spans\n"
        "- Auto-saves or downloads with one click\n"
        "- Also supports Markdown (.md) and JSON exports", LIME, CREAM,
    )

    # Slide 7: Repository Structure
    s7 = prs.slides.add_slide(blank)
    _set_bg(s7, CREAM)
    _add_textbox(s7, 0.9, 0.7, 11.5, 0.4, "07 · REPOSITORY STRUCTURE", 12, True, ORANGE)
    _add_textbox(s7, 0.9, 1.25, 11.5, 0.9, "Project Map & Automated Tests", 36, True, INK)
    _add_card(
        s7, 0.9, 2.45, 5.7, 4.1, WHITE, "BACKEND (FASTAPI)", "backend/",
        "app.py (REST, SSE, PDF)\npipeline.py (6-step orchestrator)\ntinyfish_client.py (Search & Fetch)\nadk_agents.py (Simple + ADK Split/Verdict)\nverifier.py (Plain-Python checks)\npdf_report.py (fpdf2 PDF export)\nobservability.py (Langfuse + spans)",
    )
    _add_card(
        s7, 6.8, 2.45, 5.6, 4.1, BLACK, "FRONTEND, TESTS & TRIALS", "frontend/ + tests/ + trial/",
        "frontend/index.html, styles.css, app.js, presentation.html\ntests/ (14 pytest tests: API, PDF, pipeline, verifier)\ntrial/ (sample claims, JSON, MD, PDF trail)\nEXECUTION_GUIDE.md & STEPS_TO_DO.md", LIME, CREAM,
    )

    # Slide 8: Quick Execution
    s8 = prs.slides.add_slide(blank)
    _set_bg(s8, BLACK)
    _add_textbox(s8, 0.9, 0.7, 11.5, 0.4, "08 · HOW TO RUN", 12, True, LIME)
    _add_textbox(s8, 0.9, 1.25, 11.5, 0.9, "Start Backend & Frontend in Separate Terminals", 34, True, CREAM)
    _add_card(
        s8, 0.9, 2.45, 5.7, 2.1, CREAM, "TERMINAL 1 — BACKEND (:8000)", "FastAPI + Uvicorn",
        r".\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000",
    )
    _add_card(
        s8, 6.8, 2.45, 5.6, 2.1, CREAM, "TERMINAL 2 — FRONTEND (:3000)", "Static Server",
        r".\.venv\Scripts\python.exe -m http.server 3000 --bind 127.0.0.1 --directory frontend",
    )
    _add_card(
        s8, 0.9, 4.85, 11.5, 1.65, ORANGE, "TESTS & BROWSER", "Open http://127.0.0.1:3000",
        r"Run tests: .\.venv\Scripts\pytest.exe -v   |   See STEPS_TO_DO.md and EXECUTION_GUIDE.md", BLACK, BLACK,
    )

    prs.save(str(out_path))


def generate_trial_files() -> None:
    TRIAL_DIR.mkdir(parents=True, exist_ok=True)
    report = build_demo_report()

    # 1. Sample audit trail JSON
    (TRIAL_DIR / "sample_audit_trail.json").write_text(
        json.dumps(report.model_dump(), indent=2),
        encoding="utf-8",
    )

    # 2. Sample audit trail Markdown
    md_lines = [
        f"# Reality Check Sample Audit Trail ({report.run_id})",
        f"**Claim:** {report.claim}",
        "",
    ]
    for v in report.verdicts:
        md_lines.append(f"## [{v.verdict}] {v.statement}")
        md_lines.append(v.summary)
        md_lines.append("")
        for step in v.timeline_steps:
            md_lines.append(
                f"- **{step.publisher}** ({step.published_date or 'undated'}) [{step.shift_flag}]: "
                f'"{step.exact_wording}" — {step.url}'
            )
        if v.dropped_failures:
            md_lines.append("")
            md_lines.append("**Dropped Failures (Step 04 Verify):**")
            for f in v.dropped_failures:
                md_lines.append(f"- {f.publisher} ({f.url}): {f.failure_reason}")
        md_lines.append("")
    (TRIAL_DIR / "sample_audit_trail.md").write_text("\n".join(md_lines), encoding="utf-8")

    # 3. Sample audit trail PDF
    (TRIAL_DIR / "sample_audit_trail.pdf").write_bytes(build_report_pdf(report))

    # 4. Ready-to-paste trial claims
    claims_txt = "\n".join([
        "# Trial Claims for Reality Check Engine",
        "# Paste any line below into http://127.0.0.1:3000 and click 'Trace Claim (TinyFish)'",
        "",
        '1. Mistral Vibe is an open-source coding agent for your terminal.',
        '2. OpenAI raised $122 billion to accelerate the next phase of AI.',
        '3. Python 3.14 was released with free-threaded support improvements.',
        '4. Microsoft Research Asia open-sourced Freehand, a bash-only agent harness under MIT license.',
        '5. Tech headlines claimed: "OpenAI\'s new benchmark model cut inference costs by 50% across every task and eliminated hallucinations."',
    ])
    (TRIAL_DIR / "trial_claims.txt").write_text(claims_txt + "\n", encoding="utf-8")


if __name__ == "__main__":
    generate_pptx(ROOT / "Reality_Check_Engine.pptx")
    generate_trial_files()
    print("Generated Reality_Check_Engine.pptx and trial/ files.")
