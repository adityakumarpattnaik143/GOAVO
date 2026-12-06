const API_BASE =
  window.location.port && window.location.port !== "8000"
    ? `${window.location.protocol}//${window.location.hostname}:8000`
    : "";

const PIPELINE_ORDER = ["01 Split", "02 Ledger", "03 Trace", "04 Verify", "05 Verdict", "06 Show"];
const TOKEN_KEY = "rce_access_token";

// Navigation & Auth DOM
const navTabs = document.getElementById("nav-tabs");
const tabAdmin = document.getElementById("tab-admin");
const userBadge = document.getElementById("user-badge");
const loggedInLabel = document.getElementById("logged-in-label");
const btnLogout = document.getElementById("btn-logout");

const viewLogin = document.getElementById("view-login");
const loginForm = document.getElementById("login-form");
const loginUsername = document.getElementById("login-username");
const loginPassword = document.getElementById("login-password");
const loginError = document.getElementById("login-error");

// Fact Checker DOM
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
const langfuseOpenLink = document.getElementById("langfuse-open-link");
const checkerSpanIo = document.getElementById("checker-span-io");
const btnExportJson = document.getElementById("btn-export-json");
const btnExportMd = document.getElementById("btn-export-md");
const btnExportPdf = document.getElementById("btn-export-pdf");
const chkAutoPdf = document.getElementById("chk-auto-pdf");
const pdfReadyBar = document.getElementById("pdf-ready-bar");
const pdfReadyText = document.getElementById("pdf-ready-text");
const pdfDownloadLink = document.getElementById("pdf-download-link");

// Dashboard DOM
const dashHeading = document.getElementById("dash-heading");
const dashIdentityLine = document.getElementById("dash-identity-line");
const dashSearch = document.getElementById("dash-search");
const dashVerdictFilter = document.getElementById("dash-verdict-filter");
const dashTbody = document.getElementById("dash-tbody");
const btnDashPdf = document.getElementById("btn-dash-pdf");
const btnDashRefresh = document.getElementById("btn-dash-refresh");

// Traces DOM
const lfStatusLine = document.getElementById("lf-status-line");
const tracesTbody = document.getElementById("traces-tbody");
const traceInspectorId = document.getElementById("trace-inspector-id");
const traceInspectorLink = document.getElementById("trace-inspector-link");
const traceInspectorWaterfall = document.getElementById("trace-inspector-waterfall");
const traceSpanIo = document.getElementById("trace-span-io");
const btnTracesRefresh = document.getElementById("btn-traces-refresh");

// Admin DOM
const adminSearchInput = document.getElementById("admin-search-input");
const adminUserDropdown = document.getElementById("admin-user-dropdown");
const adminUserList = document.getElementById("admin-user-list");
const adminCreateForm = document.getElementById("admin-create-form");
const adminCreateMsg = document.getElementById("admin-create-msg");
const adminDetailEmpty = document.getElementById("admin-detail-empty");
const adminDetailPanel = document.getElementById("admin-detail-panel");
const adminEditForm = document.getElementById("admin-edit-form");
const adminEditMsg = document.getElementById("admin-edit-msg");
const btnAdminDelete = document.getElementById("btn-admin-delete");
const adminUserChecksTbody = document.getElementById("admin-user-checks-tbody");
const runTimerEl = document.getElementById("run-timer");
const toastStack = document.getElementById("toast-stack");

let sampleClaim = "";
let tinyfishReady = false;
let currentReport = null;
let currentPdfUrl = null;
let currentPdfFilename = "reality-check.pdf";
let activeFilter = "ALL";
let currentUser = null;
let selectedAdminUserId = null;
let isTracingLive = false;
let timerHandle = null;

const navGlider = document.getElementById("nav-glider");
const pipelineStripEl = document.querySelector(".pipeline-strip");
const scrollProgressEl = document.getElementById("scroll-progress");
const topbarEl = document.querySelector(".topbar");

function animateCounter(el, targetValue, suffix = "", duration = 680) {
  if (!el) return;
  const target = Math.max(0, Number(targetValue) || 0);
  const start = performance.now();
  function step(now) {
    const progress = Math.min(1, (now - start) / duration);
    const eased = progress === 1 ? 1 : 1 - Math.pow(2, -10 * progress);
    const current = Math.round(target * eased);
    el.textContent = `${current}${suffix}`;
    if (progress < 1) requestAnimationFrame(step);
  }
  requestAnimationFrame(step);
}

function updateNavGlider() {
  if (!navGlider || !navTabs || navTabs.classList.contains("hidden")) return;
  const activeBtn = navTabs.querySelector(".tab-btn.active:not(.hidden)");
  if (!activeBtn) {
    navGlider.style.opacity = "0";
    return;
  }
  navGlider.style.opacity = "1";
  navGlider.style.width = `${activeBtn.offsetWidth}px`;
  navGlider.style.transform = `translateX(${activeBtn.offsetLeft - 4}px)`;
}

function initScrollProgress() {
  const onScroll = () => {
    const maxScroll = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
    const pct = Math.min(100, Math.max(0, (window.scrollY / maxScroll) * 100));
    if (scrollProgressEl) scrollProgressEl.style.width = `${pct.toFixed(1)}%`;
    if (topbarEl) topbarEl.classList.toggle("scrolled", window.scrollY > 12);
  };
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();
}

function attachSpotlightAndTilt() {
  const surfaceSel = ".kpi-card, .verdict-card, .step-card, .telemetry-card, .login-hero, .login-card, .hero, .card-box, .table-card, .trace-panel";
  const tiltSel = ".kpi-card, .step-card, .telemetry-card";

  document.addEventListener("pointermove", (e) => {
    const surface = e.target.closest?.(surfaceSel);
    if (!surface) return;
    const rect = surface.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    surface.style.setProperty("--mx", `${x}px`);
    surface.style.setProperty("--my", `${y}px`);

    if (surface.matches(tiltSel) && rect.width > 0 && rect.height > 0) {
      const rx = ((y / rect.height) - 0.5) * -5;
      const ry = ((x / rect.width) - 0.5) * 6;
      surface.style.transform = `perspective(900px) rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg) translateY(-4px)`;
    }
  });

  document.addEventListener("pointerout", (e) => {
    const surface = e.target.closest?.(tiltSel);
    if (surface && !surface.contains(e.relatedTarget)) {
      surface.style.transform = "";
    }
  });
}

function attachButtonRipples() {
  document.addEventListener("click", (e) => {
    const btn = e.target.closest?.(".btn, .cred-chip, .preset-chip, .filter-btn");
    if (!btn || btn.disabled) return;
    const rect = btn.getBoundingClientRect();
    const ripple = document.createElement("span");
    ripple.className = "btn-ripple";
    ripple.style.left = `${e.clientX - rect.left}px`;
    ripple.style.top = `${e.clientY - rect.top}px`;
    btn.appendChild(ripple);
    setTimeout(() => ripple.remove(), 620);
  });
}

function showToast(message, isError = false) {
  if (!toastStack) return;
  const el = document.createElement("div");
  el.className = `toast ${isError ? "toast-error" : ""}`;
  el.textContent = message;
  toastStack.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    el.style.transform = "translateY(8px)";
    el.style.transition = "all 0.25s ease";
    setTimeout(() => el.remove(), 260);
  }, 3400);
}

function startRunTimer() {
  const startedAt = performance.now();
  isTracingLive = true;
  if (timerHandle) clearInterval(timerHandle);
  timerHandle = setInterval(() => {
    if (runTimerEl) {
      runTimerEl.textContent = `${((performance.now() - startedAt) / 1000).toFixed(2)}s`;
    }
  }, 50);
}

function stopRunTimer() {
  isTracingLive = false;
  if (timerHandle) {
    clearInterval(timerHandle);
    timerHandle = null;
  }
}

function initAmbientCanvas() {
  const canvas = document.getElementById("ambient-canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const resize = () => {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
  };
  resize();
  window.addEventListener("resize", resize);

  const nodes = Array.from({ length: 34 }, (_, idx) => ({
    x: Math.random() * window.innerWidth,
    y: Math.random() * window.innerHeight,
    vx: (Math.random() - 0.5) * 0.45,
    vy: (Math.random() - 0.5) * 0.45,
    r: 1.5 + Math.random() * 2.2,
    tint: idx % 3 === 0 ? "ember" : idx % 3 === 1 ? "lime" : "cyan",
  }));

  const pointer = { x: -9999, y: -9999 };
  window.addEventListener("pointermove", (e) => {
    pointer.x = e.clientX;
    pointer.y = e.clientY;
  }, { passive: true });

  function frame() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const speedMult = isTracingLive ? 2.8 : 1.0;

    for (let i = 0; i < nodes.length; i++) {
      const a = nodes[i];
      a.x += a.vx * speedMult;
      a.y += a.vy * speedMult;
      if (a.x < 0 || a.x > canvas.width) a.vx *= -1;
      if (a.y < 0 || a.y > canvas.height) a.vy *= -1;

      const pd = Math.hypot(a.x - pointer.x, a.y - pointer.y);
      if (pd < 180) {
        ctx.strokeStyle = `rgba(217, 255, 102, ${((1 - pd / 180) * 0.28).toFixed(3)})`;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(pointer.x, pointer.y);
        ctx.stroke();
      }

      ctx.beginPath();
      ctx.arc(a.x, a.y, a.r, 0, Math.PI * 2);
      ctx.fillStyle = isTracingLive
        ? "rgba(255, 90, 31, 0.72)"
        : a.tint === "ember"
          ? "rgba(255, 90, 31, 0.42)"
          : a.tint === "lime"
            ? "rgba(217, 255, 102, 0.36)"
            : "rgba(92, 225, 230, 0.34)";
      ctx.fill();

      for (let j = i + 1; j < nodes.length; j++) {
        const b = nodes[j];
        const dist = Math.hypot(a.x - b.x, a.y - b.y);
        if (dist < 165) {
          const alpha = ((1 - dist / 165) * (isTracingLive ? 0.24 : 0.11)).toFixed(3);
          ctx.strokeStyle = isTracingLive ? `rgba(255, 90, 31, ${alpha})` : `rgba(255, 255, 255, ${alpha})`;
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(b.x, b.y);
          ctx.stroke();
        }
      }
    }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}

function authHeaders(extra = {}) {
  const token = localStorage.getItem(TOKEN_KEY);
  return token ? { ...extra, Authorization: `Bearer ${token}` } : extra;
}

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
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

function updateCharCount() {
  charCount.textContent = `${claimInput.value.length} chars`;
}

function switchView(viewName) {
  document.querySelectorAll(".app-view").forEach((v) => v.classList.add("hidden"));
  document.getElementById(`view-${viewName}`)?.classList.remove("hidden");
  document.querySelectorAll(".tab-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.view === viewName);
  });

  if (viewName === "dashboard") loadDashboard();
  if (viewName === "traces") loadTraces();
  if (viewName === "admin") loadAdminUsers();
  requestAnimationFrame(updateNavGlider);
}

function applyAuthUI(user, totalChecks = 0) {
  currentUser = user;
  if (!user) {
    viewLogin.classList.remove("hidden");
    navTabs.classList.add("hidden");
    userBadge.classList.add("hidden");
    document.querySelectorAll(".app-view").forEach((v) => v.classList.add("hidden"));
    return;
  }

  viewLogin.classList.add("hidden");
  navTabs.classList.remove("hidden");
  userBadge.classList.remove("hidden");
  loggedInLabel.textContent = `LOGGED IN AS ${user.username.toUpperCase()} (${user.role.toUpperCase()})`;
  tabAdmin.classList.toggle("hidden", user.role !== "admin");

  document.getElementById("hero-analyst-name").textContent = user.full_name;
  document.getElementById("hero-analyst-user").textContent = user.username;
  animateCounter(document.getElementById("hero-analyst-count"), totalChecks);
  switchView("checker");
  requestAnimationFrame(updateNavGlider);
}

async function initSession() {
  try {
    const res = await fetch(`${API_BASE}/api/health`);
    const data = await res.json();
    sampleClaim = data.sample_claim || "";
    tinyfishReady = Boolean(data.tinyfish_configured);
    setPill("pill-tinyfish", `TINYFISH: ${data.tinyfish_configured ? "READY" : "MISSING"}`, data.tinyfish_configured);
    setPill("pill-langfuse", `LANGFUSE: ${data.langfuse_configured ? "CONNECTED" : "LOCAL"}`, Boolean(data.langfuse_configured));

    if (!claimInput.value.trim() && sampleClaim) {
      claimInput.value = sampleClaim;
      updateCharCount();
    }
  } catch (err) {
    showBanner(`Backend unreachable: ${err.message}`);
  }

  const token = localStorage.getItem(TOKEN_KEY);
  if (!token) {
    applyAuthUI(null);
    return;
  }
  try {
    const meRes = await fetch(`${API_BASE}/api/auth/me`, { headers: authHeaders() });
    if (!meRes.ok) {
      localStorage.removeItem(TOKEN_KEY);
      applyAuthUI(null);
      return;
    }
    const meData = await meRes.json();
    applyAuthUI(meData.user, meData.total_checks);
  } catch {
    applyAuthUI(null);
  }
}

async function handleLogin(e) {
  e.preventDefault();
  loginError.classList.add("hidden");
  try {
    const res = await fetch(`${API_BASE}/api/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: loginUsername.value.trim(),
        password: loginPassword.value,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || "Login failed");
    }
    localStorage.setItem(TOKEN_KEY, data.access_token);
    const meRes = await fetch(`${API_BASE}/api/auth/me`, { headers: authHeaders() });
    const meData = await meRes.json();
    applyAuthUI(meData.user, meData.total_checks);
    showToast(`Signed in as ${meData.user.username} (${meData.user.role})`);
  } catch (err) {
    loginError.textContent = err.message;
    loginError.classList.remove("hidden");
  }
}

// ── Pipeline & Timeline Rendering ───────────────────────────────────────────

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
  progressFill.style.width = `${Math.round((doneCount / PIPELINE_ORDER.length) * 100)}%`;
}

function highlightWordDrift(primaryText, candidateText, isPrimary) {
  if (isPrimary || !primaryText) return escapeHtml(candidateText);
  const primaryTokens = new Set(
    primaryText.toLowerCase().replace(/[^\w.%-]+/g, " ").split(/\s+/).filter(Boolean)
  );
  return candidateText
    .split(/(\s+)/)
    .map((tok) => {
      if (/^\s+$/.test(tok)) return tok;
      const clean = tok.toLowerCase().replace(/^[^\w.%-]+|[^\w.%-]+$/g, "");
      if (!clean || primaryTokens.has(clean)) return escapeHtml(tok);
      if (/\d/.test(clean)) return `<span class="diff-num">${escapeHtml(tok)}</span>`;
      return `<span class="diff-added">${escapeHtml(tok)}</span>`;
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

  animateCounter(document.getElementById("kpi-statements"), (report.statements || []).length);
  animateCounter(document.getElementById("kpi-kept"), keptCount);
  animateCounter(document.getElementById("kpi-dropped"), droppedCount);
  animateCounter(document.getElementById("kpi-latency"), Math.round(totalMs), " ms");
}

function renderVerdicts(report) {
  verdictsContainer.innerHTML = "";
  const verdicts = (report.verdicts || []).filter(
    (v) => activeFilter === "ALL" || v.verdict === activeFilter
  );

  if (!verdicts.length) {
    verdictsContainer.innerHTML = `<div class="verdict-card"><div class="mono-label">No statements match "${escapeHtml(activeFilter)}".</div></div>`;
    return;
  }

  verdicts.forEach((v, cardIdx) => {
    const card = document.createElement("article");
    card.className = "verdict-card";
    card.style.setProperty("--card-idx", String(cardIdx));

    const steps = v.timeline_steps || [];
    const primaryStep = steps.find((s) => s.role === "primary_source") || steps[0];
    const primaryQuote = primaryStep ? primaryStep.exact_wording : "";

    const flowHtml = steps
      .map((s, idx) => {
        const pill = `
          <div class="flow-pill ${s.role === "primary_source" ? "primary" : ""}" style="--flow-idx: ${idx}">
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
      .map((step, sIdx) => {
        const isPrimary = step.role === "primary_source";
        const highlighted = highlightWordDrift(primaryQuote, step.exact_wording, isPrimary);
        return `
          <div class="timeline-node ${isPrimary ? "primary" : ""}" style="--stagger: ${sIdx}">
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

    const confPct = Math.round((v.confidence ?? 0.85) * 100);
    const circ = 138.23;
    const dashOffset = (circ * (1 - confPct / 100)).toFixed(2);
    const compareHtml = primaryStep
      ? `
        <div class="compare-split">
          <div class="compare-pane primary-pane">
            <div class="mono-label" style="color: var(--lime)">EARLIEST PRIMARY RECORD (${escapeHtml(primaryStep.publisher)})</div>
            <p>“${escapeHtml(primaryStep.exact_wording)}”</p>
          </div>
          <div class="compare-pane">
            <div class="mono-label" style="color: var(--orange)">TESTED CLAIM</div>
            <p>“${escapeHtml(v.statement)}”</p>
          </div>
        </div>
      `
      : "";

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
        <div class="verdict-right">
          <div class="conf-ring-wrap" title="Confidence ${confPct}%">
            <svg class="conf-ring" viewBox="0 0 54 54">
              <circle class="conf-ring-bg" cx="27" cy="27" r="22"></circle>
              <circle class="conf-ring-fg" cx="27" cy="27" r="22" stroke-dasharray="${circ}" stroke-dashoffset="${circ}" data-target-offset="${dashOffset}"></circle>
            </svg>
            <span class="conf-ring-text">${confPct}%</span>
          </div>
          <span class="flag-tag flag-${escapeHtml(v.verdict)}">${escapeHtml(v.verdict.replaceAll("_", " "))}</span>
        </div>
      </div>
      <p class="verdict-summary">${escapeHtml(v.summary)}</p>
      ${compareHtml}
      ${flowHtml ? `<div class="flow-strip">${flowHtml}</div>` : ""}
      ${diffItems ? `<ul class="diff-list">${diffItems}</ul>` : ""}
      <div class="timeline">${timelineHtml || "<div class='mono-label'>No verified timeline nodes.</div>"}</div>
      ${droppedHtml}
    `;
    verdictsContainer.appendChild(card);
  });

  requestAnimationFrame(() => {
    verdictsContainer.querySelectorAll(".conf-ring-fg[data-target-offset]").forEach((ring) => {
      ring.style.strokeDashoffset = ring.dataset.targetOffset;
    });
  });
}

function setLangfuseLink(linkEl, item, langfuseHost = "") {
  if (!linkEl) return;
  const traceId = item?.langfuse_trace_id;
  const baseHost = String(langfuseHost || "").replace(/\/+$/, "");
  const url = item?.langfuse_trace_url || (traceId && baseHost ? `${baseHost}/trace/${traceId}` : "");
  if (url) {
    linkEl.href = url;
    linkEl.classList.remove("hidden");
  } else {
    linkEl.removeAttribute("href");
    linkEl.classList.add("hidden");
  }
}

function renderWaterfallInto(containerEl, spans, ioEl = null) {
  containerEl.innerHTML = "";
  if (ioEl) {
    ioEl.textContent = "";
    ioEl.classList.add("hidden");
  }
  const list = spans || [];
  const maxMs = Math.max(...list.map((s) => s.duration_ms || 1), 1);

  list.forEach((sp, idx) => {
    const pct = Math.max(4, Math.min(100, Math.round(((sp.duration_ms || 0) / maxMs) * 100)));
    const row = document.createElement("div");
    row.className = ioEl ? "wf-row wf-row-clickable" : "wf-row";
    row.style.setProperty("--row-idx", String(idx));
    row.innerHTML = `
      <span>${escapeHtml(sp.step)}</span>
      <span title="${escapeHtml(JSON.stringify(sp.metadata || {}))}">${escapeHtml(sp.name)} · <small>${escapeHtml(sp.kind || "span")}</small></span>
      <div class="wf-bar-wrap">
        <div class="wf-bar kind-${escapeHtml(sp.kind)}" data-target-pct="${pct}%" style="width: 0%"></div>
      </div>
      <span class="wf-ms">${escapeHtml(sp.duration_ms)} ms</span>
    `;
    if (ioEl) {
      row.addEventListener("click", () => {
        containerEl.querySelectorAll(".wf-row-clickable").forEach((r) => r.classList.remove("selected"));
        row.classList.add("selected");
        ioEl.textContent = JSON.stringify(
          {
            span_id: sp.span_id,
            step: sp.step,
            kind: sp.kind,
            name: sp.name,
            status: sp.status,
            duration_ms: sp.duration_ms,
            input: sp.input_data || {},
            output: sp.output_data || {},
            metadata: sp.metadata || {},
          },
          null,
          2
        );
        ioEl.classList.remove("hidden");
      });
    }
    containerEl.appendChild(row);
  });

  requestAnimationFrame(() => {
    containerEl.querySelectorAll(".wf-bar[data-target-pct]").forEach((bar, idx) => {
      bar.style.transitionDelay = `${idx * 45}ms`;
      bar.style.width = bar.dataset.targetPct;
    });
  });
}

function renderReport(report, { skipPdfAuto = false } = {}) {
  currentReport = report;
  activeFilter = "ALL";
  document.querySelectorAll(".filter-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.filter === "ALL");
  });

  resultsSection.classList.remove("hidden");
  langfuseBadge.textContent = report.langfuse_enabled && report.langfuse_trace_id
    ? `LANGFUSE TRACE: ${report.langfuse_trace_id}`
    : `${report.mode.toUpperCase()} · ${(report.trace_events || []).length} SPANS`;
  setLangfuseLink(langfuseOpenLink, report);

  renderKPIs(report);
  renderVerdicts(report);
  renderWaterfallInto(waterfallList, report.trace_events || [], checkerSpanIo);
  preparePdfReport(report, { autoDownload: !skipPdfAuto && chkAutoPdf?.checked });
}

async function preparePdfReport(report, { autoDownload = false } = {}) {
  if (currentPdfUrl) {
    URL.revokeObjectURL(currentPdfUrl);
    currentPdfUrl = null;
  }
  btnExportPdf.disabled = true;
  pdfReadyBar.classList.remove("hidden");
  pdfReadyText.textContent = "GENERATING SIGNED PDF REPORT…";
  pdfDownloadLink.classList.add("hidden");

  try {
    const res = await fetch(`${API_BASE}/api/report/pdf`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify(report),
    });
    if (!res.ok) throw new Error(`PDF generation failed (${res.status})`);
    const blob = await res.blob();
    currentPdfUrl = URL.createObjectURL(blob);
    currentPdfFilename = `reality-check-${report.run_id}.pdf`;

    pdfDownloadLink.href = currentPdfUrl;
    pdfDownloadLink.download = currentPdfFilename;
    pdfDownloadLink.classList.remove("hidden");
    pdfReadyText.textContent = `PDF READY · ${currentPdfFilename} (${Math.max(1, Math.round(blob.size / 1024))} KB)`;
    btnExportPdf.disabled = false;

    if (autoDownload) triggerPdfDownload();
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
  startRunTimer();
  if (pipelineStripEl) pipelineStripEl.classList.add("is-running");
  btnDemo.disabled = true;
  btnRun.disabled = true;
  runStatus.textContent = demo ? "DEMO RUNNING…" : "TRACING LIVE…";
  appendLog(demo ? "Starting 6-step demo timeline..." : "Starting live TinyFish Search + Fetch trace...");

  try {
    const res = await fetch(`${API_BASE}/api/check/stream`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        claim,
        target_rows: Number(targetRowsSelect.value || 6),
        demo,
      }),
    });

    if (!res.ok || !res.body) throw new Error(`Request failed (${res.status})`);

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
          appendLog("Timeline rendered & saved to dashboard.");
          refreshFactCount();
        }
      }
    }
  } catch (err) {
    showBanner(err.message);
    showToast(err.message, true);
    runStatus.textContent = "ERROR";
  } finally {
    stopRunTimer();
    if (pipelineStripEl) pipelineStripEl.classList.remove("is-running");
    btnDemo.disabled = false;
    btnRun.disabled = false;
  }
}

async function refreshFactCount() {
  try {
    const res = await fetch(`${API_BASE}/api/auth/me`, { headers: authHeaders() });
    if (res.ok) {
      const data = await res.json();
      document.getElementById("hero-analyst-count").textContent = String(data.total_checks);
    }
  } catch {}
}

// ── User Dashboard ──────────────────────────────────────────────────────────

async function loadDashboard() {
  const q = encodeURIComponent(dashSearch.value.trim());
  const v = encodeURIComponent(dashVerdictFilter.value);
  const res = await fetch(`${API_BASE}/api/dashboard?q=${q}&verdict=${v}`, { headers: authHeaders() });
  if (!res.ok) return;
  const data = await res.json();

  dashHeading.textContent = `${data.user.full_name}'s Fact-Check Dashboard`;
  dashIdentityLine.textContent = `Logged in as: ${data.user.username} (${data.user.role})  |  Signature: ${data.user.signature_text}`;
  animateCounter(document.getElementById("dash-total-facts"), data.stats.total_facts);
  animateCounter(document.getElementById("dash-total-hops"), data.stats.verified_hops);
  animateCounter(document.getElementById("dash-total-dropped"), data.stats.dropped_failures);
  animateCounter(document.getElementById("dash-avg-latency"), data.stats.avg_latency_ms, " ms");
  animateCounter(document.getElementById("hero-analyst-count"), data.stats.total_facts);

  dashTbody.innerHTML = "";
  if (!data.checks.length) {
    dashTbody.innerHTML = `<tr><td colspan="7" class="mono-label">No fact checks recorded yet.</td></tr>`;
    return;
  }

  data.checks.forEach((chk, idx) => {
    const tr = document.createElement("tr");
    tr.style.setProperty("--row-idx", String(idx));
    tr.innerHTML = `
      <td class="mono-label">${escapeHtml((chk.created_at || "").slice(0, 19).replace("T", " "))}</td>
      <td>${escapeHtml(chk.claim)}</td>
      <td><span class="flag-tag flag-${escapeHtml(chk.primary_verdict)}">${escapeHtml(chk.primary_verdict.replaceAll("_", " "))}</span></td>
      <td class="mono-label">${escapeHtml(chk.mode)}</td>
      <td class="mono-label">${chk.verified_hops} / ${chk.dropped_failures}</td>
      <td class="mono-label">${chk.latency_ms} ms</td>
      <td><button type="button" class="btn btn-dark-outline">Open Timeline</button></td>
    `;
    tr.addEventListener("click", () => openSavedReport(chk.run_id));
    dashTbody.appendChild(tr);
  });
}

async function openSavedReport(runId) {
  const res = await fetch(`${API_BASE}/api/dashboard/checks/${encodeURIComponent(runId)}`, {
    headers: authHeaders(),
  });
  if (!res.ok) return;
  const report = await res.json();
  switchView("checker");
  claimInput.value = report.claim || "";
  updateCharCount();
  document.querySelectorAll(".step-card").forEach((c) => {
    c.classList.add("done");
    const st = c.querySelector(".step-state");
    if (st) st.textContent = "DONE";
  });
  progressFill.style.width = "100%";
  runStatus.textContent = "LOADED";
  renderReport(report, { skipPdfAuto: true });
}

async function downloadDashboardPdf() {
  btnDashPdf.disabled = true;
  btnDashPdf.textContent = "Generating PDF…";
  try {
    const res = await fetch(`${API_BASE}/api/dashboard/pdf`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        query: dashSearch.value.trim(),
        verdict: dashVerdictFilter.value,
      }),
    });
    if (!res.ok) throw new Error("Failed to generate summary PDF");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `fact-checks-${currentUser?.username || "user"}.pdf`;
    a.click();
    URL.revokeObjectURL(url);
  } finally {
    btnDashPdf.disabled = false;
    btnDashPdf.textContent = "Download Signed List PDF";
  }
}

// ── Langfuse & Observability Trace Explorer ─────────────────────────────────

async function loadTraces() {
  const res = await fetch(`${API_BASE}/api/traces`, { headers: authHeaders() });
  if (!res.ok) return;
  const data = await res.json();

  lfStatusLine.textContent = data.langfuse_configured
    ? `Langfuse remote connected (${data.langfuse_host}) + local SQLite span mirror.`
    : "Local Langfuse-compatible span store active (add LANGFUSE_PUBLIC_KEY & LANGFUSE_SECRET_KEY in .env to stream remotely).";

  animateCounter(document.getElementById("tr-total"), data.summary.total_traces);
  animateCounter(document.getElementById("tr-spans"), data.summary.total_spans);
  animateCounter(document.getElementById("tr-errors"), data.summary.error_spans);
  animateCounter(document.getElementById("tr-avg-ms"), data.summary.avg_trace_ms, " ms");

  setLangfuseLink(traceInspectorLink, null);
  tracesTbody.innerHTML = "";
  (data.traces || []).forEach((trItem, idx) => {
    const tr = document.createElement("tr");
    tr.style.setProperty("--row-idx", String(idx));
    tr.innerHTML = `
      <td class="mono-label">${escapeHtml(trItem.run_id)}</td>
      <td class="mono-label">${escapeHtml(trItem.username)}</td>
      <td>${escapeHtml(trItem.claim.slice(0, 75))}${trItem.claim.length > 75 ? "…" : ""}</td>
      <td><span class="flag-tag flag-${escapeHtml(trItem.primary_verdict)}">${escapeHtml(trItem.primary_verdict)}</span></td>
      <td class="mono-label">${trItem.latency_ms} ms</td>
    `;
    const selectTrace = () => {
      traceInspectorId.textContent = `${trItem.run_id} · ${trItem.username}`;
      setLangfuseLink(traceInspectorLink, trItem, data.langfuse_host);
      renderWaterfallInto(traceInspectorWaterfall, trItem.trace_events || [], traceSpanIo);
    };
    tr.addEventListener("click", selectTrace);
    tracesTbody.appendChild(tr);
    if (idx === 0) selectTrace();
  });
}

// ── Admin Console ───────────────────────────────────────────────────────────

async function loadAdminUsers() {
  const q = encodeURIComponent(adminSearchInput.value.trim());
  const res = await fetch(`${API_BASE}/api/admin/users?q=${q}`, { headers: authHeaders() });
  if (!res.ok) return;
  const data = await res.json();

  adminUserDropdown.innerHTML = `<option value="">-- Select a user (${data.users.length}) --</option>`;
  adminUserList.innerHTML = "";

  data.users.forEach((u, idx) => {
    const opt = document.createElement("option");
    opt.value = String(u.id);
    opt.textContent = `${u.full_name} (@${u.username}) [${u.role}] — ${u.total_checks} facts`;
    if (u.id === selectedAdminUserId) opt.selected = true;
    adminUserDropdown.appendChild(opt);

    const item = document.createElement("div");
    item.className = `admin-user-item ${u.id === selectedAdminUserId ? "selected" : ""}`;
    item.style.setProperty("--row-idx", String(idx));
    item.innerHTML = `
      <div>
        <strong>${escapeHtml(u.full_name)}</strong>
        <span class="mono-label"> (@${escapeHtml(u.username)})</span>
        <div class="mono-label" style="color: var(--ink-muted)">${escapeHtml(u.email)} · ${u.is_active ? "ACTIVE" : "DISABLED"}</div>
      </div>
      <div style="text-align:right">
        <span class="flag-tag ${u.role === "admin" ? "flag-ORIGINAL" : "flag-ROUNDED"}">${escapeHtml(u.role)}</span>
        <div class="mono-label" style="margin-top:4px">${u.total_checks} facts</div>
      </div>
    `;
    item.addEventListener("click", () => selectAdminUser(u.id));
    adminUserList.appendChild(item);
  });
}

async function selectAdminUser(userId) {
  if (!userId) return;
  selectedAdminUserId = Number(userId);
  adminEditMsg.textContent = "";

  const res = await fetch(`${API_BASE}/api/admin/users/${selectedAdminUserId}`, { headers: authHeaders() });
  if (!res.ok) return;
  const data = await res.json();
  const u = data.user;

  adminDetailEmpty.classList.add("hidden");
  adminDetailPanel.classList.remove("hidden");
  document.getElementById("edit-user-id").textContent = String(u.id);
  document.getElementById("edit-user-title").textContent = `${u.full_name} (@${u.username})`;
  document.getElementById("edit-user-checks-badge").textContent = `${data.total_checks} FACTS`;

  document.getElementById("edit-fullname").value = u.full_name;
  document.getElementById("edit-email").value = u.email;
  document.getElementById("edit-role").value = u.role;
  document.getElementById("edit-active").value = u.is_active ? "true" : "false";
  document.getElementById("edit-signature").value = u.signature_text || "";
  document.getElementById("edit-password").value = "";

  adminUserChecksTbody.innerHTML = "";
  if (!data.checks.length) {
    adminUserChecksTbody.innerHTML = `<tr><td colspan="4" class="mono-label">No checks performed yet.</td></tr>`;
  } else {
    data.checks.forEach((c) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td class="mono-label">${escapeHtml((c.created_at || "").slice(0, 19).replace("T", " "))}</td>
        <td>${escapeHtml(c.claim)}</td>
        <td><span class="flag-tag flag-${escapeHtml(c.primary_verdict)}">${escapeHtml(c.primary_verdict)}</span></td>
        <td class="mono-label">${c.latency_ms} ms</td>
      `;
      tr.addEventListener("click", () => openSavedReport(c.run_id));
      adminUserChecksTbody.appendChild(tr);
    });
  }
  loadAdminUsers();
}

async function handleAdminCreate(e) {
  e.preventDefault();
  adminCreateMsg.textContent = "";
  const payload = {
    username: document.getElementById("new-username").value.trim(),
    full_name: document.getElementById("new-fullname").value.trim(),
    email: document.getElementById("new-email").value.trim(),
    password: document.getElementById("new-password").value,
    role: document.getElementById("new-role").value,
    signature_text: document.getElementById("new-signature").value.trim() || null,
  };
  const res = await fetch(`${API_BASE}/api/admin/users`, {
    method: "POST",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) {
    adminCreateMsg.textContent = `ERROR: ${data.detail || "Could not create user"}`;
    return;
  }
  adminCreateForm.reset();
  adminCreateMsg.textContent = `CREATED @${data.user.username}`;
  showToast(`Created user @${data.user.username}`);
  await selectAdminUser(data.user.id);
}

async function handleAdminEdit(e) {
  e.preventDefault();
  if (!selectedAdminUserId) return;
  const payload = {
    full_name: document.getElementById("edit-fullname").value.trim(),
    email: document.getElementById("edit-email").value.trim(),
    role: document.getElementById("edit-role").value,
    is_active: document.getElementById("edit-active").value === "true",
    signature_text: document.getElementById("edit-signature").value.trim(),
  };
  const pw = document.getElementById("edit-password").value;
  if (pw) payload.password = pw;

  const res = await fetch(`${API_BASE}/api/admin/users/${selectedAdminUserId}`, {
    method: "PATCH",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) {
    adminEditMsg.textContent = `ERROR: ${data.detail || "Update failed"}`;
    return;
  }
  adminEditMsg.textContent = `SAVED CHANGES FOR @${data.user.username}`;
  showToast(`Updated @${data.user.username}`);
  await selectAdminUser(selectedAdminUserId);
}

async function handleAdminDelete() {
  if (!selectedAdminUserId) return;
  const res = await fetch(`${API_BASE}/api/admin/users/${selectedAdminUserId}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  const data = await res.json();
  if (!res.ok) {
    adminEditMsg.textContent = `ERROR: ${data.detail || "Delete failed"}`;
    return;
  }
  selectedAdminUserId = null;
  adminDetailPanel.classList.add("hidden");
  adminDetailEmpty.classList.remove("hidden");
  showToast("User deleted");
  await loadAdminUsers();
}

// ── Event Listeners ─────────────────────────────────────────────────────────

loginForm.addEventListener("submit", handleLogin);
document.querySelectorAll(".cred-chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    loginUsername.value = chip.dataset.user || "";
    loginPassword.value = chip.dataset.pass || "";
    showToast(`Quick-filled @${chip.dataset.user || "user"}`);
    document.getElementById("btn-login-submit")?.focus();
  });
});

btnLogout.addEventListener("click", () => {
  localStorage.removeItem(TOKEN_KEY);
  applyAuthUI(null);
});

document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => switchView(btn.dataset.view));
});

document.querySelectorAll(".preset-chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    document.querySelectorAll(".preset-chip").forEach((c) => c.classList.remove("selected-chip"));
    chip.classList.add("selected-chip");
    claimInput.value = chip.dataset.claim || "";
    updateCharCount();
    const box = document.querySelector(".claim-box");
    if (box) {
      box.classList.remove("flash-glow");
      void box.offsetWidth;
      box.classList.add("flash-glow");
    }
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
btnExportPdf.addEventListener("click", triggerPdfDownload);
btnExportJson.addEventListener("click", () => {
  if (currentReport) {
    downloadFile(`reality-check-${currentReport.run_id}.json`, JSON.stringify(currentReport, null, 2), "application/json");
  }
});
btnExportMd.addEventListener("click", () => {
  if (!currentReport) return;
  const lines = [`# Reality Check Report (${currentReport.mode.toUpperCase()})`, `**Claim:** ${currentReport.claim}`, ""];
  (currentReport.verdicts || []).forEach((v) => {
    lines.push(`## [${v.verdict}] ${v.statement}`, v.summary, "");
    (v.timeline_steps || []).forEach((s) => lines.push(`- **${s.publisher}** (${s.published_date || "undated"}) [${s.shift_flag}]: "${s.exact_wording}" — ${s.url}`));
    lines.push("");
  });
  downloadFile(`reality-check-${currentReport.run_id}.md`, lines.join("\n"), "text/markdown");
});

dashSearch.addEventListener("input", loadDashboard);
dashVerdictFilter.addEventListener("change", loadDashboard);
btnDashRefresh.addEventListener("click", loadDashboard);
btnDashPdf.addEventListener("click", downloadDashboardPdf);
btnTracesRefresh.addEventListener("click", loadTraces);

adminSearchInput.addEventListener("input", loadAdminUsers);
adminUserDropdown.addEventListener("change", () => {
  if (adminUserDropdown.value) selectAdminUser(adminUserDropdown.value);
});
adminCreateForm.addEventListener("submit", handleAdminCreate);
adminEditForm.addEventListener("submit", handleAdminEdit);
btnAdminDelete.addEventListener("click", handleAdminDelete);

window.addEventListener("resize", () => requestAnimationFrame(updateNavGlider));

initScrollProgress();
attachSpotlightAndTilt();
attachButtonRipples();
initAmbientCanvas();
initSession();
