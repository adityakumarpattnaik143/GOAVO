"""Generate an AI-narrated 1080p HD showcase video (demo_video.mp4) covering RBAC Admin, Adityakumar, Odisha 1936, and Langfuse v5."""

from __future__ import annotations

import asyncio
from functools import lru_cache
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont
import edge_tts


ROOT = Path(__file__).resolve().parent.parent
OUT_VIDEO = ROOT / "demo_video.mp4"
LIVE_REPORT_PATH = ROOT / "trial" / "odisha_live_report.json"

W, H = 1920, 1080
FPS = 24
VOICE = "en-IN-PrabhatNeural"

BG = (9, 10, 14)
PANEL = (19, 21, 30)
PANEL_ALT = (26, 29, 41)
CREAM = (245, 241, 232)
MUTED = (162, 158, 149)
ORANGE = (255, 90, 31)
LIME = (217, 255, 102)
CYAN = (92, 225, 230)
PURPLE = (184, 146, 255)
AMBER = (255, 181, 71)
GREEN = (42, 209, 123)
BORDER = (52, 56, 74)


@lru_cache(maxsize=48)
def _font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/consolab.ttf", "C:/Windows/Fonts/consola.ttf"]
        if mono
        else (
            ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
            if bold
            else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
        )
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _probe_duration(media_path: Path) -> float:
    proc = subprocess.run(["ffmpeg", "-i", str(media_path)], capture_output=True, text=True, check=False)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
    if not m:
        return 7.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def _new_canvas() -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    for gx in range(0, W, 64):
        draw.line([gx, 0, gx, H], fill=(17, 19, 27), width=1)
    for gy in range(0, H, 64):
        draw.line([0, gy, W, gy], fill=(17, 19, 27), width=1)
    # Top HUD bar
    draw.rectangle([0, 0, W, 68], fill=(12, 13, 19))
    draw.line([0, 68, W, 68], fill=BORDER, width=2)
    draw.rounded_rectangle([54, 22, 74, 42], radius=4, fill=ORANGE)
    draw.text((90, 21), "REALITY CHECK ENGINE   |   TINYFISH x PLAIN PYTHON x LANGFUSE V5 x RBAC", font=_font(20, bold=True, mono=True), fill=LIME)
    draw.rounded_rectangle([1470, 17, 1660, 50], radius=16, fill=(24, 34, 22), outline=LIME, width=1)
    draw.text((1490, 24), "TINYFISH: READY", font=_font(16, bold=True, mono=True), fill=LIME)
    draw.rounded_rectangle([1676, 17, 1876, 50], radius=16, fill=(22, 30, 36), outline=CYAN, width=1)
    draw.text((1693, 24), "LANGFUSE: LIVE", font=_font(16, bold=True, mono=True), fill=CYAN)
    return img


def _draw_caption(img: Image.Image, text: str) -> None:
    draw = ImageDraw.Draw(img)
    bar_h = 82
    draw.rectangle([0, H - bar_h, W, H], fill=(11, 12, 17))
    draw.line([0, H - bar_h, W, H - bar_h], fill=ORANGE, width=3)
    f = _font(25, bold=False)
    bbox = draw.textbbox((0, 0), text, font=f)
    tw = bbox[2] - bbox[0]
    draw.text(((W - tw) // 2, H - bar_h + 25), text, font=f, fill=CREAM)


def _card(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    kicker: str,
    title: str,
    body: str,
    fill: tuple[int, int, int] = PANEL,
    outline: tuple[int, int, int] = BORDER,
    kicker_color: tuple[int, int, int] = ORANGE,
    title_color: tuple[int, int, int] = CREAM,
    body_color: tuple[int, int, int] = MUTED,
) -> None:
    x0, y0, x1, y1 = box
    draw.rounded_rectangle([x0, y0, x1, y1], radius=16, fill=fill, outline=outline, width=2)
    draw.text((x0 + 26, y0 + 22), kicker, font=_font(18, bold=True, mono=True), fill=kicker_color)
    draw.text((x0 + 26, y0 + 54), title, font=_font(30, bold=True), fill=title_color)
    draw.text((x0 + 26, y0 + 104), body, font=_font(21), fill=body_color)


def _scene_intro(progress: float) -> Image.Image:
    img = _new_canvas()
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([80, 108, 560, 144], radius=18, fill=(24, 34, 20), outline=LIME, width=1)
    draw.text((100, 117), "OBSIDIAN FORENSIC STUDIO  ·  V3.0", font=_font(17, bold=True, mono=True), fill=LIME)

    draw.text((80, 172), "Paste any claim.", font=_font(82, bold=True), fill=CREAM)
    draw.text((80, 266), "Trace it to the source.", font=_font(82, bold=True), fill=ORANGE)
    draw.text(
        (80, 382),
        "Full-stack forensic verification with Admin & User RBAC, TinyFish Search & Fetch,\n"
        "anti-hallucination Python guardrails, live Langfuse v5 Cloud traces, and signed PDFs.",
        font=_font(29),
        fill=(210, 205, 196),
    )

    badges = [
        ("ORIGINAL", PANEL_ALT, CREAM),
        ("MATCHES", (20, 48, 34), GREEN),
        ("ROUNDED", (34, 44, 16), LIME),
        ("CHANGED", (50, 36, 16), AMBER),
        ("MISQUOTED", (52, 20, 22), (255, 130, 130)),
    ]
    visible = max(1, min(len(badges), int(progress * 6.5) + 1))
    bx = 80
    for label, bg, fg in badges[:visible]:
        draw.rounded_rectangle([bx, 500, bx + 220, 560], radius=28, fill=bg, outline=fg, width=2)
        draw.text((bx + 36, 517), label, font=_font(22, bold=True, mono=True), fill=fg)
        bx += 242

    steps = [
        ("01", "Split"), ("02", "Ledger"), ("03", "Trace"),
        ("04", "Verify"), ("05", "Verdict"), ("06", "Show"),
    ]
    active_step = min(5, int(progress * 6.5))
    sx = 80
    for idx, (num, label) in enumerate(steps):
        col = LIME if idx == active_step else BORDER
        draw.rounded_rectangle([sx, 625, sx + 275, 865], radius=14, fill=PANEL, outline=col, width=3 if idx == active_step else 1)
        draw.text((sx + 22, 650), num, font=_font(26, bold=True, mono=True), fill=LIME if idx == active_step else ORANGE)
        draw.text((sx + 22, 700), label, font=_font(36, bold=True), fill=CREAM)
        draw.text((sx + 22, 765), ["Atomic claims", "TinyFish fetch", "Primary record", "Python guardrail", "Rule & score", "Diff + Langfuse"][idx], font=_font(21), fill=MUTED)
        sx += 296

    _draw_caption(img, "Reality Check Engine combines TinyFish discovery, Plain-Python guardrails, RBAC, and Langfuse v5 telemetry.")
    return img


def _scene_admin(progress: float) -> Image.Image:
    img = _new_canvas()
    draw = ImageDraw.Draw(img)
    draw.text((80, 100), "02  |  ADMIN PRIVILEGES & RBAC USER MANAGEMENT", font=_font(20, bold=True, mono=True), fill=ORANGE)
    draw.text((80, 136), "Logged in as: admin (Full RBAC Control)", font=_font(54, bold=True), fill=CREAM)

    # Left: Admin User Search & Directory
    _card(
        draw, (80, 230, 930, 910),
        "ADMIN CONSOLE  ·  SEARCH, DROPDOWN & AUDIT",
        "Manage All Accounts",
        "Admin privileges: Create, Edit, Search, Dropdown-Select & Delete users,\nplus inspect any analyst's performed fact-checks & Langfuse traces.",
        fill=PANEL, outline=CYAN, kicker_color=CYAN,
    )
    users = [
        ("admin", "System Administrator", "admin@realitycheck.local", "ADMIN"),
        ("Adityakumar", "Aditya WIPRO", "adityawipro.com", "USER · NEW"),
        ("aditya", "Aditya Kumar Pattnaik", "aditya@realitycheck.local", "USER"),
        ("priya", "Priya Sharma", "priya@realitycheck.local", "USER"),
        ("rohan", "Rohan Verma", "rohan@realitycheck.local", "USER"),
    ]
    uy = 420
    for idx, (uname, fname, email, role) in enumerate(users):
        hl = ORANGE if idx == 1 else BORDER
        bg = (42, 24, 18) if idx == 1 else PANEL_ALT
        draw.rounded_rectangle([110, uy, 895, uy + 82], radius=12, fill=bg, outline=hl, width=2 if idx == 1 else 1)
        draw.text((132, uy + 14), f"{fname}  (@{uname})", font=_font(24, bold=True), fill=CREAM)
        draw.text((132, uy + 46), email, font=_font(18, mono=True), fill=MUTED)
        draw.rounded_rectangle([710, uy + 20, 875, uy + 58], radius=16, fill=(24, 34, 20), outline=LIME if idx == 1 else BORDER, width=1)
        draw.text((730, uy + 29), role, font=_font(16, bold=True, mono=True), fill=LIME if idx == 1 else CREAM)
        uy += 94

    # Right: Create User Form animated
    _card(
        draw, (970, 230, 1840, 910),
        "POST /api/admin/users  ·  CREATING USER ACCOUNT",
        "Add New Analyst: Adityakumar",
        "Provisioned cleanly via Admin Console with PBKDF2 password hashing.",
        fill=PANEL, outline=ORANGE, kicker_color=ORANGE,
    )
    fields = [
        ("USERNAME", "Adityakumar"),
        ("FULL NAME", "Aditya WIPRO"),
        ("EMAIL", "adityawipro.com"),
        ("PASSWORD", "user@123"),
        ("ROLE & SIGNATURE", "role: user  |  signature: Aditya WIPRO"),
    ]
    fy = 405
    step_show = int(progress * 6.5) + 1
    for idx, (lbl, val) in enumerate(fields):
        draw.text((1005, fy), lbl, font=_font(16, bold=True, mono=True), fill=MUTED)
        draw.rounded_rectangle([1005, fy + 24, 1805, fy + 74], radius=10, fill=(11, 12, 18), outline=LIME if idx < step_show else BORDER, width=2)
        shown = val if idx < step_show else ""
        draw.text((1022, fy + 37), shown, font=_font(22, bold=True, mono=True), fill=CREAM)
        fy += 92

    if progress > 0.72:
        draw.rounded_rectangle([1005, 855, 1805, 895], radius=10, fill=(22, 52, 34), outline=GREEN, width=2)
        draw.text((1025, 864), "STATUS: CREATED @Adityakumar (id: 6)  —  READY FOR SIGN IN", font=_font(18, bold=True, mono=True), fill=GREEN)

    _draw_caption(img, "Admin logs in, inspects users via search/dropdown, and creates Adityakumar (Aditya WIPRO | adityawipro.com).")
    return img


def _scene_odisha_run(progress: float, report: dict) -> Image.Image:
    img = _new_canvas()
    draw = ImageDraw.Draw(img)
    draw.text((80, 100), "03  |  SIGNED IN AS @Adityakumar (Aditya WIPRO)", font=_font(20, bold=True, mono=True), fill=LIME)
    draw.text((80, 136), "Live Reality Check Execution — Odisha 1936 Claim", font=_font(52, bold=True), fill=CREAM)

    draw.rounded_rectangle([80, 224, 1840, 355], radius=16, fill=PANEL, outline=ORANGE, width=2)
    draw.text((110, 242), "PASTED CLAIM (USER: Adityakumar)", font=_font(18, bold=True, mono=True), fill=ORANGE)
    draw.text(
        (110, 280),
        '"Odisha state formed on 1st april 1936 , and became first indian state based on langauage before independence."',
        font=_font(27, bold=True),
        fill=CREAM,
    )

    # Progress bar
    pct = min(1.0, progress * 1.15)
    draw.rounded_rectangle([80, 385, 1840, 412], radius=12, fill=PANEL_ALT, outline=BORDER, width=1)
    draw.rounded_rectangle([82, 387, max(120, int(82 + 1756 * pct)), 410], radius=10, fill=LIME)

    steps = [
        ("01 Split", "python:split_claim_simple", "Extracted entity 'Odisha', day '1', year '1936'", "27.5 ms"),
        ("02 Ledger", "tinyfish:search_and_fetch_ledger", "Searched & fetched 5 repeat coverage candidates", "12,937 ms"),
        ("03 Trace", "tinyfish:trace_primary_source", "Located earliest record: historyofodisha.in", "24,406 ms"),
        ("04 Verify", "verifier:plain_python", "Kept 4 verbatim matches; dropped 2 quote mismatches", "23.4 ms"),
        ("05 Verdict", "python:rule_verdict_simple", "Confidence 82% — logged evaluation scores", "0.9 ms"),
        ("06 Show", "timeline:assemble_report", "Synced to SQLite + Langfuse Cloud trace", "0.2 ms"),
    ]
    active = min(5, int(progress * 6.3))
    sy = 442
    for idx, (st, tool, desc, ms) in enumerate(steps):
        done = idx < active or progress > 0.92
        cur = idx == active and not done
        col = GREEN if done else (LIME if cur else BORDER)
        draw.rounded_rectangle([80, sy, 1840, sy + 72], radius=12, fill=PANEL, outline=col, width=2 if (cur or done) else 1)
        draw.text((106, sy + 22), st, font=_font(22, bold=True, mono=True), fill=LIME if cur else (GREEN if done else MUTED))
        draw.text((280, sy + 22), tool, font=_font(20, mono=True), fill=CYAN)
        draw.text((760, sy + 22), desc, font=_font(21), fill=CREAM)
        state_lbl = "DONE  " + ms if done else ("RUNNING…" if cur else "WAIT")
        draw.text((1660, sy + 22), state_lbl, font=_font(19, bold=True, mono=True), fill=GREEN if done else (LIME if cur else MUTED))
        sy += 84

    _draw_caption(img, "Adityakumar signs in with user@123 and runs TinyFish Search + Micro-Batch Fetch on the Odisha 1936 claim.")
    return img


def _scene_odisha_elaborated(progress: float, report: dict) -> Image.Image:
    img = _new_canvas()
    draw = ImageDraw.Draw(img)
    draw.text((80, 100), "04  |  VERIFIED FORENSIC TIMELINE  ·  RUN afe08677e9fd", font=_font(20, bold=True, mono=True), fill=LIME)
    draw.text((80, 136), "Odisha Statehood Verified: 1 April 1936 (First Linguistic Province)", font=_font(48, bold=True), fill=CREAM)

    # Top 3 cards elaborating historical verdict + guardrail verification
    _card(
        draw, (80, 224, 650, 428),
        "PRIMARY RECORD  ·  historyofodisha.in",
        "1 April 1936 — Utkal Dibas",
        '"Because Odisha became a separate province\non 1 April 1936, the first province formed\non the basis of language." (HTTP 200)',
        fill=PANEL, outline=LIME, kicker_color=LIME, body_color=CREAM,
    )
    _card(
        draw, (675, 224, 1255, 428),
        "GOVT RECORD  ·  rcscomp.odisha.gov.in",
        "Pre-Independence Reorganization",
        "Constituted under Govt of India Act 1935\nfrom Bihar & Orissa, Madras & Central Provinces\n— 11 years before 1947 independence.",
        fill=PANEL, outline=CYAN, kicker_color=CYAN, body_color=CREAM,
    )
    _card(
        draw, (1280, 224, 1840, 428),
        "ANTI-HALLUCINATION GUARDRAIL",
        "4 Kept · 2 Dropped · 82% Conf",
        "Verbatim quote & entity relevance checks kept\n4 verified hops & rejected 2 unverified snippets.\nZero off-topic city drift.",
        fill=PANEL, outline=ORANGE, kicker_color=ORANGE, body_color=CREAM,
    )

    # Chronological Hop Table
    hops = [
        ("PRIMARY #1", "historyofodisha.in", "2024-02-28", "ORIGINAL", "Because Odisha became a separate province on 1 April 1936, the first province formed on the basis of language."),
        ("HOP #2", "indiastatestory.in", "2024-10-14", "MATCHES", "Odisha was officially formed on April 1, 1936, by unifying the Odia-speaking districts of Madras, Central & Bihar."),
        ("HOP #3", "impriindia.com", "2025-04-04", "CHANGED", "Utkala Dibasa, also known as Odisha Foundation Day, is celebrated annually on April 1st (1936)."),
        ("HOP #4", "rcscomp.odisha.gov.in", "Govt Record", "MATCHES", "Odisha became a separate province on 1 April 1936, formed on a linguistic basis... celebrated as Odisha Day."),
    ]
    visible = max(1, min(len(hops), int(progress * 5.2) + 1))
    hy = 460
    for tag, pub, dt, flag, quote in hops[:visible]:
        draw.rounded_rectangle([80, hy, 1840, hy + 112], radius=12, fill=PANEL_ALT, outline=LIME if tag == "PRIMARY #1" else BORDER, width=2 if tag == "PRIMARY #1" else 1)
        draw.text((104, hy + 16), f"{tag}  ·  {pub}  ({dt})", font=_font(20, bold=True, mono=True), fill=LIME if tag == "PRIMARY #1" else CYAN)
        draw.rounded_rectangle([1660, hy + 14, 1815, hy + 48], radius=14, fill=(24, 34, 20), outline=AMBER if flag == "CHANGED" else LIME, width=1)
        draw.text((1686, hy + 21), flag, font=_font(16, bold=True, mono=True), fill=AMBER if flag == "CHANGED" else LIME)
        draw.text((104, hy + 54), f'"{quote}"', font=_font(22), fill=CREAM)
        hy += 126

    _draw_caption(img, "Verified across 4 authoritative sources: Odisha formed April 1, 1936 as British India's first linguistic province.")
    return img


def _scene_langfuse(progress: float, report: dict) -> Image.Image:
    img = _new_canvas()
    draw = ImageDraw.Draw(img)
    trace_id = report.get("langfuse_trace_id") or "c7d762ed8893682235a41192b370f911"
    draw.text((80, 100), "05  |  LANGFUSE V5 CLOUD TELEMETRY  (https://us.cloud.langfuse.com)", font=_font(20, bold=True, mono=True), fill=CYAN)
    draw.text((80, 136), "Full Span Waterfall, I/O Payloads & Evaluation Scores", font=_font(48, bold=True), fill=CREAM)

    # Top Banner with live trace link & scores
    draw.rounded_rectangle([80, 220, 1840, 326], radius=14, fill=PANEL, outline=LIME, width=2)
    draw.text((106, 238), f"LANGFUSE TRACE ID: {trace_id}   |   USER: Adityakumar   |   LATENCY: 38,653 ms", font=_font(21, bold=True, mono=True), fill=LIME)
    draw.text((106, 276), "SCORES LOGGED:  verdict='CHANGED'   |   confidence=0.82   |   verified_hops=4   |   dropped_failures=2   |   OPEN IN LANGFUSE ->", font=_font(19, mono=True), fill=CYAN)

    spans = [
        ("00 Pipeline", "chain", "reality_check_run", 38653.0, (155, 152, 144)),
        ("01 Split", "agent", "python:split_claim_simple", 27.5, CYAN),
        ("02 Ledger", "retriever", "tinyfish:search_and_fetch_ledger", 12937.1, LIME),
        ("03 Trace", "tool", "tinyfish:trace_primary_source", 24406.2, ORANGE),
        ("04 Verify", "guardrail", "verifier:plain_python", 23.4, AMBER),
        ("05 Verdict", "evaluator", "python:rule_verdict_simple", 0.9, PURPLE),
        ("06 Show", "pipeline", "timeline:assemble_report", 0.2, (155, 152, 144)),
    ]
    sy = 354
    ease = min(1.0, progress * 1.35)
    for step, kind, name, ms, col in spans:
        draw.rounded_rectangle([80, sy, 1840, sy + 72], radius=10, fill=PANEL_ALT, outline=BORDER, width=1)
        draw.text((104, sy + 23), step, font=_font(19, bold=True, mono=True), fill=CREAM)
        draw.rounded_rectangle([265, sy + 20, 410, sy + 52], radius=12, fill=BG, outline=col, width=1)
        draw.text((280, sy + 26), kind.upper(), font=_font(15, bold=True, mono=True), fill=col)
        draw.text((435, sy + 23), name, font=_font(19, mono=True), fill=CREAM)
        # Animated bar
        bar_max = 760
        pct = max(0.03, ms / 38653.0)
        draw.rounded_rectangle([900, sy + 26, 900 + bar_max, sy + 46], radius=8, fill=BG)
        draw.rounded_rectangle([900, sy + 26, 900 + max(24, int(bar_max * pct * ease)), sy + 46], radius=8, fill=col)
        draw.text((1700, sy + 23), f"{ms:,.1f} ms", font=_font(19, bold=True, mono=True), fill=LIME)
        sy += 84

    _draw_caption(img, "Every span, I/O payload, user_id, and evaluation score streams live to Langfuse v5 on us.cloud.langfuse.com.")
    return img


def _scene_outro() -> Image.Image:
    img = _new_canvas()
    draw = ImageDraw.Draw(img)
    draw.text((80, 100), "06  |  PERSONAL DASHBOARD, SIGNED PDF & DELIVERABLES", font=_font(20, bold=True, mono=True), fill=ORANGE)
    draw.text((80, 136), "Signed Audit Trails, 10-Slide Deck & 20/20 Passing Tests", font=_font(48, bold=True), fill=CREAM)

    _card(
        draw, (80, 235, 930, 560),
        "SIGNED USER PDF DOSSIER",
        "Attributed to Aditya WIPRO",
        "Generated via fpdf2 for single checks or full dashboard lists:\n"
        "- Full Name: Aditya WIPRO\n"
        "- Logged in as: Adityakumar (adityawipro.com)\n"
        "- UTC Timestamp + Signature Line: Aditya WIPRO\n"
        "- Includes verdicts, quotes, verified URLs & Langfuse Trace ID",
        fill=PANEL, outline=LIME, kicker_color=LIME, body_color=CREAM,
    )
    _card(
        draw, (970, 235, 1840, 560),
        "COMPLETE DELIVERABLES & TESTS",
        "20 / 20 Pytest Passing",
        "- Standalone offline report: trail.html\n"
        "- 10-slide web deck (presentation.html) + PPTX\n"
        "- Live DB + Admin CRUD + Langfuse v5 tracer tests\n"
        "- Anti-hallucination verifier & TinyFish micro-batch tests\n"
        "- GitHub: github.com/adityakumarpattnaik143/GOAVO",
        fill=PANEL, outline=CYAN, kicker_color=CYAN, body_color=CREAM,
    )
    _card(
        draw, (80, 600, 1840, 880),
        "READY TO RUN LOCALLY",
        "Reality Check Engine  —  http://127.0.0.1:3000",
        "Admin Login   : admin / Admin@12345  (Create, Edit, Search, Dropdown, Audit, Delete users)\n"
        "User Login    : Adityakumar / user@123  (Aditya WIPRO · adityawipro.com)\n"
        "Langfuse Cloud: https://us.cloud.langfuse.com   |   Backend FastAPI: http://127.0.0.1:8000",
        fill=(24, 18, 16), outline=ORANGE, kicker_color=ORANGE, title_color=LIME, body_color=CREAM,
    )
    _draw_caption(img, "Reality Check Engine: TinyFish x Plain Python x Langfuse v5 Cloud x RBAC Admin & Signed PDF Reports.")
    return img


async def _synth_audio(scenes: list[tuple[str, str]], tmp_dir: Path) -> list[tuple[str, Path, float]]:
    results: list[tuple[str, Path, float]] = []
    for name, text in scenes:
        print(f"[tts] generating {name}...", flush=True)
        mp3_path = tmp_dir / f"{name}.mp3"
        comm = edge_tts.Communicate(text, VOICE, rate="+6%")
        await comm.save(str(mp3_path))
        dur = _probe_duration(mp3_path) + 0.45
        results.append((name, mp3_path, dur))
    return results


def build_video() -> None:
    report = json.loads(LIVE_REPORT_PATH.read_text(encoding="utf-8")) if LIVE_REPORT_PATH.exists() else {}

    scenes = [
        (
            "01_intro",
            "Namaste and welcome to Reality Check Engine, an obsidian dark-glass forensic intelligence studio built with TinyFish live web retrieval, Plain Python anti-hallucination guardrails, role-based access control, and Langfuse version five Cloud observability.",
        ),
        (
            "02_admin",
            "Let us begin by logging in as Admin using username admin and password Admin at one two three four five. Inside the Admin Console, an administrator has full privileges to search all users, filter via dropdown, edit roles and PDF signatures, inspect any user's audit history, and delete or create accounts. Here, the admin creates a new user with username Adityakumar, Full Name Aditya WIPRO, email adityawipro dot com, and password user at one two three.",
        ),
        (
            "03_odisha_run",
            "Next, we sign in as Adityakumar using password user at one two three and paste the historical claim: Odisha state formed on 1st April 1936, and became first Indian state based on language before independence. Clicking Trace Claim launches our six-step pipeline powered by TinyFish Search and resilient micro-batch Fetch.",
        ),
        (
            "04_odisha_elaborated",
            "The live trace verifies four authoritative sources, including history of odisha dot in, india state story dot in, impri india dot com, and the official Government of Odisha portal rcscomp dot odisha dot gov dot in. It elaborates the complete history: constituted on 1st April 1936 under the Government of India Act 1935 by unifying Odia-speaking districts from Bihar and Orissa Province, Madras Presidency, and Central Provinces, Odisha became the first Indian province formed on a linguistic basis eleven years before independence—celebrated every year as Utkal Dibas. Plain Python guardrails verified all four hops and dropped two secondary snippets that failed verbatim quote verification, with zero off-topic hallucinations.",
        ),
        (
            "05_langfuse",
            "Now let us look at the complete Langfuse version five telemetry connected live to u s dot cloud dot langfuse dot com. For run a f e zero eight six seven seven e nine f d, Langfuse captured trace ID c seven d seven six two e d eight eight nine three six eight two two three five a four one one nine two b three seven zero f nine one one across thirty-eight thousand six hundred fifty-three milliseconds. Every step is typed semantically—chain, agent, retriever, tool, guardrail, and evaluator—with full input and output JSON payloads, Adityakumar user attribution, evaluation scores for verdict, confidence zero point eight two, four verified hops, and two dropped failures, plus a one-click Open in Langfuse button.",
        ),
        (
            "06_outro",
            "Finally, Adityakumar's personal dashboard tracks every fact check performed and downloads cryptographically attested signed PDFs stamped with Full Name Aditya WIPRO, Logged in as Adityakumar, UTC timestamp, verification seal, and signature—alongside offline trail dot html, our ten-slide deck, PowerPoint file, and twenty out of twenty passing tests.",
        ),
    ]

    renderers = {
        "01_intro": _scene_intro,
        "02_admin": _scene_admin,
        "03_odisha_run": lambda p: _scene_odisha_run(p, report),
        "04_odisha_elaborated": lambda p: _scene_odisha_elaborated(p, report),
        "05_langfuse": lambda p: _scene_langfuse(p, report),
        "06_outro": lambda _p: _scene_outro(),
    }

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        audio_clips = asyncio.run(_synth_audio(scenes, tmp))

        segment_videos: list[Path] = []
        for name, mp3_path, dur in audio_clips:
            n_frames = max(1, int(math.ceil(dur * FPS)))
            print(f"[video] encoding {name} ({n_frames} frames, {dur:.1f}s)...", flush=True)
            seg_path = tmp / f"{name}.mp4"
            cmd = [
                "ffmpeg", "-y",
                "-f", "rawvideo", "-vcodec", "rawvideo",
                "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
                "-i", "-",
                "-i", str(mp3_path),
                "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-shortest",
                str(seg_path),
            ]
            ffmpeg_log = tmp / f"{name}_ffmpeg.log"
            with ffmpeg_log.open("wb") as err_f:
                proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err_f)
                assert proc.stdin is not None
                fn = renderers[name]
                if name == "06_outro":
                    raw = fn(1.0).tobytes()
                    for _ in range(n_frames):
                        proc.stdin.write(raw)
                else:
                    for f_idx in range(n_frames):
                        prog = f_idx / max(1, n_frames - 1)
                        proc.stdin.write(fn(prog).tobytes())
                proc.stdin.close()
                proc.wait()
            if proc.returncode != 0:
                raise RuntimeError(f"ffmpeg failed on {name}: {ffmpeg_log.read_text(errors='ignore')}")
            segment_videos.append(seg_path)

        concat_file = tmp / "concat.txt"
        concat_file.write_text("\n".join(f"file '{p.as_posix()}'" for p in segment_videos), encoding="utf-8")
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", str(OUT_VIDEO)],
            check=True,
            capture_output=True,
        )

    final_dur = _probe_duration(OUT_VIDEO)
    print(f"Created {OUT_VIDEO} ({OUT_VIDEO.stat().st_size} bytes, {final_dur:.1f}s)", flush=True)


if __name__ == "__main__":
    build_video()
