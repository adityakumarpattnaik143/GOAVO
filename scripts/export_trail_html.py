"""Export standalone self-contained trail.html using the live Odisha 1936 run (or live pipeline)."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from backend.config import get_settings
from backend.demo_data import build_demo_report
from backend.models import RealityCheckReport
from backend.pipeline import run_reality_check


ROOT = Path(__file__).resolve().parent.parent
LIVE_REPORT_PATH = ROOT / "trial" / "odisha_live_report.json"


async def main() -> None:
    claim = "Odisha state formed on 1st april 1936 , and became first indian state based on langauage before independence."
    if LIVE_REPORT_PATH.exists():
        report = RealityCheckReport.model_validate_json(LIVE_REPORT_PATH.read_text(encoding="utf-8"))
    else:
        settings = get_settings()
        if settings.has_tinyfish:
            try:
                report = await run_reality_check(claim, settings, ledger_target_rows=6, user_label="Adityakumar")
            except Exception:
                report = build_demo_report(claim)
        else:
            report = build_demo_report(claim)

    css = (ROOT / "frontend" / "styles.css").read_text(encoding="utf-8")
    app_js = (ROOT / "frontend" / "app.js").read_text(encoding="utf-8")
    index_html = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")

    payload_json = json.dumps(report.model_dump())
    patched_js = app_js.replace("initSession();", "// standalone trail.html skips live session auth poll")
    boot_script = f"""
  <script>
    {patched_js}
    (function hydrateStandaloneTrail() {{
      const report = {payload_json};
      applyAuthUI({{ username: "Adityakumar", full_name: "Aditya WIPRO", email: "adityawipro.com", role: "user", signature_text: "Aditya WIPRO" }}, 1);
      claimInput.value = report.claim;
      updateCharCount();
      hideBanner();
      setPill("pill-tinyfish", "TINYFISH: READY", true);
      setPill("pill-langfuse", report.langfuse_enabled ? "LANGFUSE: CONNECTED" : "LANGFUSE: LOCAL", Boolean(report.langfuse_enabled));
      document.querySelectorAll(".step-card").forEach((c) => {{
        c.classList.add("done");
        const st = c.querySelector(".step-state");
        if (st) st.textContent = "DONE";
      }});
      progressFill.style.width = "100%";
      runStatus.textContent = "COMPLETE";
      renderReport(report, {{ skipPdfAuto: true }});
      if (pdfReadyBar) pdfReadyBar.classList.add("hidden");
    }})();
  </script>
</body>"""

    standalone = index_html.replace('<link rel="stylesheet" href="./styles.css" />', f"<style>\n{css}\n</style>")
    standalone = standalone.replace('  <script src="./app.js"></script>\n</body>', boot_script)
    (ROOT / "trail.html").write_text(standalone, encoding="utf-8")
    print(f"Wrote trail.html with {len(report.verdicts)} verdict(s) and trace {report.langfuse_trace_id}.")


if __name__ == "__main__":
    asyncio.run(main())
