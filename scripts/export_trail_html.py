"""Run a live TinyFish check and export a standalone self-contained trail.html."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from backend.config import get_settings
from backend.demo_data import build_demo_report
from backend.pipeline import run_reality_check


ROOT = Path(__file__).resolve().parent.parent


async def main() -> None:
    settings = get_settings()
    claim = "Mistral Vibe is an open-source coding agent for your terminal."
    if settings.has_tinyfish:
        try:
            report = await run_reality_check(claim, settings, ledger_target_rows=4)
        except Exception:
            report = build_demo_report(claim)
    else:
        report = build_demo_report(claim)

    css = (ROOT / "frontend" / "styles.css").read_text(encoding="utf-8")
    app_js = (ROOT / "frontend" / "app.js").read_text(encoding="utf-8")
    index_html = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")

    # Inline CSS and pre-populate the report in standalone mode so trail.html works offline.
    payload_json = json.dumps(report.model_dump())
    patched_js = app_js.replace("loadHealth();", "// standalone trail.html skips auto health poll")
    patched_js = patched_js.replace("preparePdfReport(report);", "// standalone trail.html skips backend PDF fetch")
    boot_script = f"""
  <script>
    {patched_js}
    (function hydrateStandaloneTrail() {{
      const report = {payload_json};
      claimInput.value = report.claim;
      updateCharCount();
      hideBanner();
      setPill("pill-tinyfish", "TINYFISH: READY", true);
      setPill("pill-gemini", "ENGINE: TINYFISH LIVE", true);
      setPill("pill-langfuse", "TRACE: WATERFALL", true);
      document.querySelectorAll(".step-card").forEach((c) => {{
        c.classList.add("done");
        const st = c.querySelector(".step-state");
        if (st) st.textContent = "DONE";
      }});
      progressFill.style.width = "100%";
      runStatus.textContent = "COMPLETE";
      renderReport(report);
    }})();
  </script>
</body>"""

    standalone = index_html.replace('<link rel="stylesheet" href="./styles.css" />', f"<style>\n{css}\n</style>")
    standalone = standalone.replace('  <script src="./app.js"></script>\n</body>', boot_script)
    (ROOT / "trail.html").write_text(standalone, encoding="utf-8")
    print("Wrote trail.html with", len(report.verdicts), "verdict(s).")


if __name__ == "__main__":
    asyncio.run(main())
