const API_BASE =
  window.location.port && window.location.port !== "8000"
    ? `${window.location.protocol}//${window.location.hostname}:8000`
    : "";

const PIPELINE_ORDER = ["01 Split", "02 Ledger", "03 Trace", "04 Verify", "05 Verdict", "06 Show"];

const claimInput = document.getElementById("claim-input");
const charCount = document.getElementById("char-count");
const targetRowsSelect = document.getElementById("target-rows");
const btnSample = document.getElementById("btn-sample");
const btnDemo = document.getElementById("btn-demo");
const btnRun = document.getElementById("btn-run");
const configBanner = document.getElementById("config-banner");
const runStatus = document.getElementById("run-status");
const progressFill = document.getElementById("progress-fill");
const liveLogs = document.getElementById("live-logs");
const resultsSection = document.getElementById("results-section");
const verdictsContainer = document.getElementById("verdicts-container");
const waterfallList = document.getElementById("waterfall-list");
const langfuseBadge = document.getElementById("langfuse-badge");
const btnExportJson = document.getElementById("btn-export-json");
const btnExportMd = document.getElementById("btn-export-md");
const btnExportPdf = document.getElementById("btn-export-pdf");
const chkAutoPdf = document.getElementById("chk-auto-pdf");
const pdfReadyBar = document.getElementById("pdf-ready-bar");
const pdfReadyText = document.getElementById("pdf-ready-text");
const pdfDownloadLink = document.getElementById("pdf-download-link");

let sampleClaim = "";
let tinyfishReady = false;
let currentReport = null;
let currentPdfUrl = null;
let currentPdfFilename = "reality-check.pdf";
let activeFilter = "ALL";

function updateCharCount() {
  charCount.textContent = `${claimInput.value.length} chars`;
}

async function loadHealth() {
  try {
    const res = await fetch(`${API_BASE}/api/health`);
    const data = await res.json();
    sampleClaim = data.sample_claim || "";
    tinyfishReady = Boolean(data.tinyfish_configured);

    setPill("pill-tinyfish", `TINYFISH: ${data.tinyfish_configured ? "READY" : "MISSING"}`, data.tinyfish_configured);
    setPill(
      "pill-gemini",
      data.gemini_configured ? `ENGINE: ADK + TINYFISH` : "ENGINE: TINYFISH LIVE",
      true
    );
    setPill("pill-langfuse", `TRACE: ${data.langfuse_configured ? "LANGFUSE" : "WATERFALL"}`, true);

    if (!claimInput.value.trim() && sampleClaim) {
      claimInput.value = sampleClaim;
      updateCharCount();
    }
    if (!data.tinyfish_configured) {
      showBanner("TINYFISH_API_KEY is missing in .env. Add it and restart the backend, or click 'Demo Mode'.");
    } else {
      hideBanner();
    }
  } catch (err) {
    showBanner(`Failed to connect to backend (${API_BASE || window.location.origin}): ${err.message}`);
  }
}

function setPill(id, text, ok) {
  const el = document.getElementById(id);
  el.textContent = text;
  el.classList.remove("ok", "warn");
  el.classList.add(ok ? "ok" : "warn");
}

function showBanner(msg) {
  configBanner.textContent = msg;
  configBanner.classList.remove("hidden");
}

function hideBanner() {
  configBanner.classList.add("hidden");
}

function resetPipelineUI() {
  document.querySelectorAll(".step-card").forEach((card) => {
    card.classList.remove("active", "done");
    const st = card.querySelector(".step-state");
    if (st) st.textContent = "WAIT";
  });
  progressFill.style.width = "0%";
  liveLogs.innerHTML = "";
  liveLogs.classList.remove("hidden");
}

function appendLog(text) {
  const line = document.createElement("div");
  line.textContent = `[${new Date().toLocaleTimeString()}] ${text}`;
  liveLogs.appendChild(line);
  liveLogs.scrollTop = liveLogs.scrollHeight;
}

function setStepState(stepName, state) {
  const card = document.querySelector(`.step-card[data-step="${stepName}"]`);
  if (!card) return;
  card.classList.remove("active", "done");
  const st = card.querySelector(".step-state");
  if (state) {
    card.classList.add(state);
    if (st) st.textContent = state === "active" ? "RUN…" : "DONE";
  }
  const doneCount = document.querySelectorAll(".step-card.done").length;
  const pct = Math.round((doneCount / PIPELINE_ORDER.length) * 100);
  progressFill.style.width = `${pct}%`;
}

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function highlightWordDrift(primaryText, candidateText, isPrimary) {
  if (isPrimary || !primaryText) {
    return escapeHtml(candidateText);
  }
  const primaryTokens = new Set(
    primaryText
      .toLowerCase()
      .replace(/[^\w.%-]+/g, " ")
      .split(/\s+/)
      .filter(Boolean)
  );
  return candidateText
    .split(/(\s+)/)
    .map((tok) => {
      if (/^\s+$/.test(tok)) return tok;
      const clean = tok.toLowerCase().replace(/^[^\w.%-]+|[^\w.%-]+$/g, "");
      if (!clean || primaryTokens.has(clean)) {
        return escapeHtml(tok);
      }
      if (/\d/.test(clean)) {
        return `<span class="diff-num" title="Number differs from primary source">${escapeHtml(tok)}</span>`;
      }
      return `<span class="diff-added" title="Wording introduced after primary source">${escapeHtml(tok)}</span>`;
    })
    .join("");
}

function renderKPIs(report) {
  const verdicts = report.verdicts || [];
  const keptCount = verdicts.reduce((acc, v) => acc + (v.timeline_steps || []).length, 0);
  const droppedCount = verdicts.reduce((acc, v) => acc + (v.dropped_failures || []).length, 0);
  const pipelineSpan = (report.trace_events || []).find((s) => s.step === "00 Pipeline");
  const totalMs = pipelineSpan
    ? pipelineSpan.duration_ms
    : (report.trace_events || []).reduce((acc, s) => acc + (s.duration_ms || 0), 0);

  document.getElementById("kpi-statements").textContent = String((report.statements || []).length);
  document.getElementById("kpi-kept").textContent = String(keptCount);
  document.getElementById("kpi-dropped").textContent = String(droppedCount);
  document.getElementById("kpi-latency").textContent = `${Math.round(totalMs)} ms`;
}

function renderVerdicts(report) {
  verdictsContainer.innerHTML = "";
  const verdicts = (report.verdicts || []).filter(
    (v) => activeFilter === "ALL" || v.verdict === activeFilter
  );

  if (!verdicts.length) {
    verdictsContainer.innerHTML = `<div class="verdict-card"><div class="mono-label">No statements match filter "${escapeHtml(activeFilter)}".</div></div>`;
    return;
  }

  verdicts.forEach((v) => {
    const card = document.createElement("article");
    card.className = "verdict-card";

    const steps = v.timeline_steps || [];
    const primaryStep = steps.find((s) => s.role === "primary_source") || steps[0];
    const primaryQuote = primaryStep ? primaryStep.exact_wording : "";

    const flowHtml = steps
      .map((s, idx) => {
        const pill = `
          <div class="flow-pill ${s.role === "primary_source" ? "primary" : ""}">
            <div class="mono-label">${s.role === "primary_source" ? "PRIMARY" : `HOP #${s.order}`}</div>
            <div><strong>${escapeHtml(s.publisher)}</strong></div>
            <div class="mono-label">${escapeHtml(s.published_date || "undated")} · ${escapeHtml(s.shift_flag)}</div>
          </div>
        `;
        return idx < steps.length - 1 ? `${pill}<span class="flow-arrow">→</span>` : pill;
      })
      .join("");

    const diffItems = (v.diff_notes || []).map((d) => `<li>${escapeHtml(d)}</li>`).join("");

    const timelineHtml = steps
      .map((step) => {
        const isPrimary = step.role === "primary_source";
        const highlighted = highlightWordDrift(primaryQuote, step.exact_wording, isPrimary);
        return `
          <div class="timeline-node ${isPrimary ? "primary" : ""}">
            <div class="node-meta">
              <div>
                <span class="mono-label">${isPrimary ? "PRIMARY SOURCE" : `STEP #${step.order}`}</span>
                <strong> · ${escapeHtml(step.publisher)}</strong>
                ${step.published_date ? `<span class="mono-label"> (${escapeHtml(step.published_date)})</span>` : ""}
              </div>
              <span class="flag-tag flag-${escapeHtml(step.shift_flag)}">${escapeHtml(step.shift_flag)}</span>
            </div>
            <blockquote class="node-quote">“${highlighted}”</blockquote>
            <div class="node-footer">
              <span>${escapeHtml(step.shift_note || "")}</span>
              <a href="${escapeHtml(step.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(step.url)}</a>
            </div>
          </div>
        `;
      })
      .join("");

    const droppedHtml = (v.dropped_failures || []).length
      ? `
        <div class="dropped-box">
          <div class="mono-label">04 VERIFY · DROPPED FAILURES (${v.dropped_failures.length})</div>
          <ul>
            ${v.dropped_failures
              .map(
                (f) =>
                  `<li><strong>${escapeHtml(f.publisher)}</strong> (${escapeHtml(f.url)}): ${escapeHtml(
                    f.failure_reason || "Failed check"
                  )}</li>`
              )
              .join("")}
          </ul>
        </div>
      `
      : "";

    card.innerHTML = `
      <div class="verdict-top">
        <div>
          <div class="mono-label">STATEMENT ${escapeHtml(v.statement_id)}</div>
          <div class="verdict-statement">${escapeHtml(v.statement)}</div>
        </div>
        <span class="flag-tag flag-${escapeHtml(v.verdict)}">${escapeHtml(v.verdict.replaceAll("_", " "))}</span>
      </div>
      <p class="verdict-summary">${escapeHtml(v.summary)}</p>
      ${flowHtml ? `<div class="flow-strip">${flowHtml}</div>` : ""}
      ${diffItems ? `<ul class="diff-list">${diffItems}</ul>` : ""}
      <div class="timeline">${timelineHtml || "<div class='mono-label'>No verified timeline nodes.</div>"}</div>
      ${droppedHtml}
    `;
    verdictsContainer.appendChild(card);
  });
}

function renderWaterfall(report) {
  waterfallList.innerHTML = "";
  const spans = report.trace_events || [];
  const maxMs = Math.max(...spans.map((s) => s.duration_ms || 1), 1);

  spans.forEach((sp) => {
    const pct = Math.max(4, Math.min(100, Math.round(((sp.duration_ms || 0) / maxMs) * 100)));
    const row = document.createElement("div");
    row.className = "wf-row";
    row.innerHTML = `
      <span>${escapeHtml(sp.step)}</span>
      <span title="${escapeHtml(JSON.stringify(sp.metadata || {}))}">${escapeHtml(sp.name)}</span>
      <div class="wf-bar-wrap">
        <div class="wf-bar kind-${escapeHtml(sp.kind)}" style="width: ${pct}%"></div>
      </div>
      <span class="wf-ms">${escapeHtml(sp.duration_ms)} ms</span>
    `;
    waterfallList.appendChild(row);
  });
}

function renderReport(report) {
  currentReport = report;
  activeFilter = "ALL";
  document.querySelectorAll(".filter-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.filter === "ALL");
  });

  resultsSection.classList.remove("hidden");
  langfuseBadge.textContent = report.langfuse_enabled && report.langfuse_trace_id
    ? `LANGFUSE TRACE: ${report.langfuse_trace_id}`
    : `${report.mode.toUpperCase()} · ${(report.trace_events || []).length} SPANS`;

  renderKPIs(report);
  renderVerdicts(report);
  renderWaterfall(report);
  preparePdfReport(report);
}

async function preparePdfReport(report) {
  if (currentPdfUrl) {
    URL.revokeObjectURL(currentPdfUrl);
    currentPdfUrl = null;
  }
  btnExportPdf.disabled = true;
  pdfReadyBar.classList.remove("hidden");
  pdfReadyText.textContent = "GENERATING PDF REPORT…";
  pdfDownloadLink.classList.add("hidden");

  try {
    const res = await fetch(`${API_BASE}/api/report/pdf`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(report),
    });
    if (!res.ok) {
      throw new Error(`PDF generation failed (${res.status})`);
    }
    const blob = await res.blob();
    currentPdfUrl = URL.createObjectURL(blob);
    currentPdfFilename = `reality-check-${report.run_id}.pdf`;

    pdfDownloadLink.href = currentPdfUrl;
    pdfDownloadLink.download = currentPdfFilename;
    pdfDownloadLink.classList.remove("hidden");
    pdfReadyText.textContent = `PDF READY · ${currentPdfFilename} (${Math.max(1, Math.round(blob.size / 1024))} KB)`;
    btnExportPdf.disabled = false;

    if (chkAutoPdf && chkAutoPdf.checked) {
      triggerPdfDownload();
    }
  } catch (err) {
    pdfReadyText.textContent = `PDF ERROR: ${err.message}`;
  }
}

function triggerPdfDownload() {
  if (!currentPdfUrl) return;
  const a = document.createElement("a");
  a.href = currentPdfUrl;
  a.download = currentPdfFilename;
  a.click();
}

function downloadFile(filename, content, mime) {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

function exportMarkdown() {
  if (!currentReport) return;
  const lines = [
    `# Reality Check Report (${currentReport.mode.toUpperCase()})`,
    `**Claim:** ${currentReport.claim}`,
    `**Run ID:** ${currentReport.run_id}`,
    "",
  ];
  (currentReport.verdicts || []).forEach((v) => {
    lines.push(`## [${v.verdict}] ${v.statement}`);
    lines.push(v.summary, "");
    (v.timeline_steps || []).forEach((s) => {
      lines.push(`- **${s.publisher}** (${s.published_date || "undated"}) [${s.shift_flag}]: "${s.exact_wording}" — ${s.url}`);
    });
    lines.push("");
  });
  downloadFile(`reality-check-${currentReport.run_id}.md`, lines.join("\n"), "text/markdown");
}

async function runStream({ demo }) {
  const claim = claimInput.value.trim();
  if (!claim) {
    showBanner("Paste a claim first.");
    return;
  }
  if (!demo && !tinyfishReady) {
    showBanner("TINYFISH_API_KEY is missing in .env. Add it or click 'Demo Mode'.");
    return;
  }

  hideBanner();
  resetPipelineUI();
  btnDemo.disabled = true;
  btnRun.disabled = true;
  runStatus.textContent = demo ? "DEMO RUNNING…" : "TRACING LIVE…";
  appendLog(demo ? "Starting 6-step demo timeline..." : "Starting live TinyFish Search + Fetch trace...");

  try {
    const res = await fetch(`${API_BASE}/api/check/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        claim,
        target_rows: Number(targetRowsSelect.value || 6),
        demo,
      }),
    });

    if (!res.ok || !res.body) {
      throw new Error(`Request failed (${res.status})`);
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      const chunks = buffer.split("\n\n");
      buffer = chunks.pop() || "";

      for (const chunk of chunks) {
        const line = chunk.split("\n").find((l) => l.startsWith("data:"));
        if (!line) continue;
        const evt = JSON.parse(line.slice(5).trim());

        if (evt.type === "step_started") {
          setStepState(evt.step, "active");
          appendLog(`Started ${evt.step}`);
        } else if (evt.type === "step_completed") {
          setStepState(evt.step, "done");
          appendLog(`Completed ${evt.step}`);
        } else if (evt.type === "log") {
          appendLog(`[${evt.step}] ${evt.message}`);
        } else if (evt.type === "error") {
          showBanner(evt.message);
          appendLog(`ERROR: ${evt.message}`);
          runStatus.textContent = "FAILED";
        } else if (evt.type === "report") {
          renderReport(evt.report);
          progressFill.style.width = "100%";
          runStatus.textContent = "COMPLETE";
          appendLog("Timeline rendered.");
        }
      }
    }
  } catch (err) {
    showBanner(err.message);
    runStatus.textContent = "ERROR";
  } finally {
    btnDemo.disabled = false;
    btnRun.disabled = false;
  }
}

document.querySelectorAll(".preset-chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    claimInput.value = chip.dataset.claim || "";
    updateCharCount();
  });
});

document.querySelectorAll(".filter-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    activeFilter = btn.dataset.filter || "ALL";
    document.querySelectorAll(".filter-btn").forEach((b) => b.classList.toggle("active", b === btn));
    if (currentReport) renderVerdicts(currentReport);
  });
});

claimInput.addEventListener("input", updateCharCount);
btnSample.addEventListener("click", () => {
  if (sampleClaim) {
    claimInput.value = sampleClaim;
    updateCharCount();
  }
});
btnDemo.addEventListener("click", () => runStream({ demo: true }));
btnRun.addEventListener("click", () => runStream({ demo: false }));
btnExportJson.addEventListener("click", () => {
  if (currentReport) {
    downloadFile(
      `reality-check-${currentReport.run_id}.json`,
      JSON.stringify(currentReport, null, 2),
      "application/json"
    );
  }
});
btnExportMd.addEventListener("click", exportMarkdown);
btnExportPdf.addEventListener("click", triggerPdfDownload);

loadHealth();
