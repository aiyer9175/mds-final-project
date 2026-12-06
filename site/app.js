/* Factual/UI logic only -- no analytical claims are generated here, just
 * the already-computed numbers from analysis/outputs/, reshaped into charts. */
"use strict";

const COLORS = {
  blue: "#2a78d6", orange: "#eb6834", aqua: "#1baf7a",
  muted: "#898781", grid: "#e1e0d9", ink: "#0b0b0b",
  baselineInk: "#c3c2b7", good: "#0ca30c", serious: "#ec835a",
};
const SVG_NS = "http://www.w3.org/2000/svg";
const CAT_COLOR = { ordinary: COLORS.muted, canonical: COLORS.blue, "platform-driven": COLORS.orange };
const WORK_COLOR = { op13: COLORS.blue, op31no2: COLORS.orange, op27no2: COLORS.aqua };
const WORK_LABEL = { op13: "Pathétique", op31no2: "Tempest", op27no2: "Moonlight", op2no3: "Op. 2 No. 3" };

function fmtWork(work) {
  const m = work.match(/^op(\d+)(?:no(\d+))?([a-z])?$/);
  if (!m) return work;
  const [, num, no, letter] = m;
  return `Op. ${num}${letter || ""}${no ? `, No. ${no}` : ""}`;
}
function fmtInt(n) { return n == null ? "—" : n.toLocaleString("en-US"); }
function fmtAxisNumber(n) {
  if (n >= 1e6) return `${(n / 1e6).toFixed(n >= 1e7 ? 0 : 1)}M`;
  if (n >= 1e3) return `${(n / 1e3).toFixed(0)}K`;
  return String(Math.round(n));
}
function fmtMMSS(s) { const m = Math.floor(s / 60), r = s % 60; return `${m}:${String(r).padStart(2, "0")}`; }
function romanOnly(title) { const m = (title || "").match(/^([IVX]+)\./); return m ? m[1] : title; }
function svgEl(tag, attrs = {}) {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  return el;
}
async function fetchJSON(path) {
  const res = await fetch(path);
  if (!res.ok) throw new Error(`fetch failed: ${path}`);
  return res.json();
}
function groupBySonata(movements) {
  const map = new Map();
  for (const m of movements) {
    if (!map.has(m.sonata_no)) map.set(m.sonata_no, { work: m.work, sonata_no: m.sonata_no, nickname: m.nickname, movements: [] });
    map.get(m.sonata_no).movements.push(m);
  }
  for (const g of map.values()) g.movements.sort((a, b) => a.movement - b.movement);
  return [...map.values()].sort((a, b) => a.sonata_no - b.sonata_no);
}
function sonataLabel(g) {
  return `No. ${g.sonata_no}${g.nickname ? ` “${g.nickname}”` : ""} (${fmtWork(g.work)})`;
}
function fillSonataSelect(select, groups) {
  select.innerHTML = "";
  for (const g of groups) {
    const opt = document.createElement("option");
    opt.value = g.sonata_no;
    opt.textContent = sonataLabel(g);
    select.appendChild(opt);
  }
}

/* ---------------- Piece 1: carry-over funnel ---------------- */
function initFunnel(movements, baseline) {
  const groups = groupBySonata(movements);
  const select = document.getElementById("funnel-sonata");
  fillSonataSelect(select, groups);
  const famousSonata = groups.find((g) => g.movements.some((m) => m.is_famous));
  select.value = famousSonata ? famousSonata.sonata_no : groups[0].sonata_no;

  const rateInput = document.getElementById("funnel-rate");
  const rateOut = document.getElementById("funnel-rate-value");
  rateInput.value = Math.round(baseline.option_B.median * 100);
  rateOut.textContent = `${rateInput.value}%`;

  function render() {
    const g = groups.find((x) => String(x.sonata_no) === select.value);
    renderFunnel(g, Number(rateInput.value));
  }
  select.addEventListener("change", render);
  rateInput.addEventListener("input", () => { rateOut.textContent = `${rateInput.value}%`; render(); });
  render();
}

function renderFunnel(group, ratePct) {
  const svg = document.getElementById("funnel-chart");
  svg.innerHTML = "";
  const movements = group.movements;
  const rate = ratePct / 100;
  const w = 640, h = 300, margin = { top: 24, right: 16, bottom: 48, left: 54 };
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  const plotW = w - margin.left - margin.right;
  const plotH = h - margin.top - margin.bottom;

  const actual = movements.map((m) => (m.plays == null ? 999 : m.plays));
  const expected = [actual[0]];
  for (let i = 1; i < movements.length; i++) expected.push(expected[i - 1] * rate);
  const maxVal = Math.max(...actual, ...expected) * 1.12;

  const yTicks = 4;
  for (let t = 0; t <= yTicks; t++) {
    const v = (maxVal / yTicks) * t;
    const y = margin.top + plotH - (v / maxVal) * plotH;
    svg.appendChild(svgEl("line", { x1: margin.left, x2: w - margin.right, y1: y, y2: y, stroke: COLORS.grid, "stroke-width": 1 }));
    const lbl = svgEl("text", { x: margin.left - 8, y: y + 3, "text-anchor": "end", "font-size": 10, fill: COLORS.muted });
    lbl.textContent = fmtAxisNumber(v);
    svg.appendChild(lbl);
  }

  const groupW = plotW / movements.length;
  const barW = Math.min(groupW * 0.32, 48);

  movements.forEach((m, i) => {
    const gx = margin.left + i * groupW + groupW / 2;
    const expH = (expected[i] / maxVal) * plotH;
    const actH = (actual[i] / maxVal) * plotH;
    svg.appendChild(svgEl("rect", { x: gx - barW - 2, y: margin.top + plotH - expH, width: barW, height: Math.max(expH, 0), fill: COLORS.grid }));
    const color = m.is_famous ? COLORS.orange : COLORS.blue;
    svg.appendChild(svgEl("rect", { x: gx + 2, y: margin.top + plotH - actH, width: barW, height: Math.max(actH, 0), fill: color }));
    if (m.censored) {
      const t = svgEl("text", { x: gx + 2 + barW / 2, y: margin.top + plotH - actH - 6, "text-anchor": "middle", "font-size": 9, fill: COLORS.muted });
      t.textContent = "<1,000";
      svg.appendChild(t);
    }
    const label = svgEl("text", { x: gx, y: h - margin.bottom + 18, "text-anchor": "middle", "font-size": 11, fill: COLORS.muted });
    label.textContent = romanOnly(m.movement_title);
    svg.appendChild(label);
  });

  const legend = document.querySelector("#piece-funnel .legend") || document.createElement("div");
  legend.className = "legend";
  legend.innerHTML = `
    <span><span class="legend-swatch" style="background:${COLORS.grid}"></span>expected (pure carry-over)</span>
    <span><span class="legend-swatch" style="background:${COLORS.blue}"></span>actual (ordinary movement)</span>
    <span><span class="legend-swatch" style="background:${COLORS.orange}"></span>actual (famous movement)</span>`;
  if (!document.querySelector("#piece-funnel .legend")) document.getElementById("piece-funnel").insertBefore(legend, document.getElementById("funnel-table"));

  const table = document.getElementById("funnel-table");
  table.innerHTML = `<table><thead><tr><th>Movement</th><th>Expected</th><th>Actual</th></tr></thead><tbody>
    ${movements.map((m, i) => `<tr><td>${romanOnly(m.movement_title)}</td><td>${fmtInt(Math.round(expected[i]))}</td><td>${m.censored ? "&lt;1,000" : fmtInt(actual[i])}</td></tr>`).join("")}
  </tbody></table>`;
}

/* ---------------- Piece 2: step-ratio overview ---------------- */
function initStepsChart(barSteps, baseline) {
  const checkbox = document.getElementById("steps-famous-only");
  const render = () => renderStepsChart(barSteps, baseline, checkbox.checked);
  checkbox.addEventListener("change", render);
  render();

  document.querySelector("#breaks figcaption").innerHTML =
    `Each dot is one movement-to-movement step in Daniel Barenboim's complete 1984 recording (log scale; 1&times; = no change).
     Blue/orange dots touch a famous movement (Pathétique II, Moonlight I/III canonical; Tempest III platform-driven). Hover or tap a dot for plays and duration.
     Gray band: the ordinary-step baseline (median ${baseline.option_B.median.toFixed(2)}&times;, 95% CI ${baseline.option_B.ci95[0].toFixed(2)}&ndash;${baseline.option_B.ci95[1].toFixed(2)}).`;

  const table = document.getElementById("steps-table");
  table.innerHTML = `<table><thead><tr><th>Sonata</th><th>Step</th><th>Ratio</th><th>Plays before</th><th>Plays after</th><th>Category</th></tr></thead><tbody>
    ${barSteps.map((r) => `<tr><td>${r.sonata_no}</td><td>${r.step}</td><td>${r.ratio.toFixed(2)}&times;</td><td>${fmtInt(r.plays_before)}</td><td>${fmtInt(r.plays_after)}</td><td>${r.cat}</td></tr>`).join("")}
  </tbody></table>`;
}

function renderStepsChart(barSteps, baseline, famousOnly) {
  const svg = document.getElementById("steps-chart");
  svg.innerHTML = "";
  const w = 920, h = 440, margin = { top: 20, right: 20, bottom: 42, left: 56 };
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  const plotW = w - margin.left - margin.right;
  const plotH = h - margin.top - margin.bottom;

  const ratios = barSteps.map((d) => d.ratio);
  const domainMin = Math.min(...ratios) * 0.85, domainMax = Math.max(...ratios) * 1.15;
  const logMin = Math.log(domainMin), logMax = Math.log(domainMax);
  const yPos = (v) => margin.top + plotH - ((Math.log(v) - logMin) / (logMax - logMin)) * plotH;
  const xPos = (sonataNo) => margin.left + ((sonataNo - 1) / 31) * plotW;

  const [lo, hi] = baseline.option_B.ci95;
  svg.appendChild(svgEl("rect", { x: margin.left, y: yPos(hi), width: plotW, height: yPos(lo) - yPos(hi), fill: COLORS.baselineInk, opacity: 0.22 }));
  const medY = yPos(baseline.option_B.median);
  svg.appendChild(svgEl("line", { x1: margin.left, x2: w - margin.right, y1: medY, y2: medY, stroke: COLORS.muted, "stroke-width": 1, "stroke-dasharray": "4,3" }));

  for (const tick of [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100]) {
    if (tick < domainMin || tick > domainMax) continue;
    const y = yPos(tick);
    svg.appendChild(svgEl("line", { x1: margin.left, x2: w - margin.right, y1: y, y2: y, stroke: COLORS.grid, "stroke-width": 1 }));
    const lbl = svgEl("text", { x: margin.left - 8, y: y + 3, "text-anchor": "end", "font-size": 10, fill: COLORS.muted });
    lbl.textContent = `${tick}×`;
    svg.appendChild(lbl);
  }
  for (const s of [1, 8, 14, 17, 22, 32]) {
    const x = xPos(s);
    const lbl = svgEl("text", { x, y: h - margin.bottom + 16, "text-anchor": "middle", "font-size": 10, fill: COLORS.muted });
    lbl.textContent = s;
    svg.appendChild(lbl);
  }
  const xlabel = svgEl("text", { x: margin.left + plotW / 2, y: h - 4, "text-anchor": "middle", "font-size": 11, fill: COLORS.muted });
  xlabel.textContent = "Sonata number (Barenboim, 1984)";
  svg.appendChild(xlabel);

  const tooltip = document.getElementById("steps-tooltip");
  const wrap = document.querySelector("#piece-steps .chart-wrap");

  barSteps.forEach((r) => {
    const cx = xPos(r.sonata_no), cy = yPos(r.ratio);
    const dim = famousOnly && r.cat === "ordinary";
    const dot = svgEl("circle", {
      cx, cy, r: 4.2, fill: CAT_COLOR[r.cat], opacity: dim ? 0.15 : 0.92,
      stroke: "#fcfcfb", "stroke-width": 0.6, style: "cursor:pointer",
    });
    dot.addEventListener("pointerenter", (e) => showStepTooltip(e, r, tooltip, wrap));
    dot.addEventListener("pointermove", (e) => showStepTooltip(e, r, tooltip, wrap));
    dot.addEventListener("pointerleave", () => { tooltip.hidden = true; });
    svg.appendChild(dot);
  });

  let legend = document.querySelector("#piece-steps .legend");
  if (!legend) {
    legend = document.createElement("div");
    legend.className = "legend";
    document.getElementById("piece-steps").insertBefore(legend, document.getElementById("steps-tooltip"));
  }
  legend.innerHTML = `
    <span><span class="legend-swatch" style="background:${COLORS.muted}"></span>ordinary step</span>
    <span><span class="legend-swatch" style="background:${COLORS.blue}"></span>famous (canonical)</span>
    <span><span class="legend-swatch" style="background:${COLORS.orange}"></span>famous (platform-driven)</span>`;
}

function showStepTooltip(e, r, tooltip, wrap) {
  const rect = wrap.getBoundingClientRect();
  tooltip.hidden = false;
  tooltip.style.left = `${e.clientX - rect.left}px`;
  tooltip.style.top = `${e.clientY - rect.top}px`;
  tooltip.innerHTML = `<strong>${fmtWork(r.work)}, ${r.step}</strong><br>
    ${r.ratio.toFixed(2)}&times; &middot; ${fmtInt(r.plays_before)} &rarr; ${fmtInt(r.plays_after)} plays<br>
    ${fmtMMSS(r.duration_s_before)} &rarr; ${fmtMMSS(r.duration_s_after)}`;
}

/* ---------------- Piece 3: concentration, filterable by label type ---------------- */
function gini(values) {
  const x = [...values].sort((a, b) => a - b);
  const n = x.length, sum = x.reduce((a, b) => a + b, 0);
  if (n < 2 || sum === 0) return NaN;
  let num = 0;
  x.forEach((v, i) => { num += (i + 1) * v; });
  return (2 * num) / (n * sum) - (n + 1) / n;
}
function hhi(shares) { return shares.reduce((a, b) => a + b * b, 0); }

function initConcentration(conc, concSummary) {
  const select = document.getElementById("conc-label-filter");
  const render = () => renderConcentration(conc, select.value);
  select.addEventListener("change", render);
  render();

  document.querySelector("#heard figcaption").innerHTML =
    `Concentration of plays across recordings (HHI, 0&ndash;1 — higher means one recording dominates), each famous movement
     next to its own work's ordinary-movement baseline. Recomputed live from only the recordings matching the label-type
     filter above — a real robustness check, not a static chart. "(n &lt;1,000)" marks how many of that group's recordings
     have a play count below Spotify's royalty-eligible threshold.`;
}

function renderConcentration(conc, filter) {
  const groups = {};
  for (const r of conc) {
    (groups[`${r.work}|${r.focus_label}`] ??= []).push(r);
  }
  const rows = [];
  for (const [key, recs] of Object.entries(groups)) {
    const [work, focus_label] = key.split("|");
    const filtered = filter === "all" ? recs : recs.filter((r) => r.label_type === filter);
    if (filtered.length === 0) continue;
    const total = filtered.reduce((a, r) => a + r.value, 0);
    const shares = filtered.map((r) => r.value / total);
    const nCensored = filtered.filter((r) => r.censored).length;
    rows.push({ work, focus_label, n: filtered.length, nCensored, hhi: hhi(shares), gini: gini(filtered.map((r) => r.value)),
      isComparison: focus_label.includes("comparison") });
  }
  rows.sort((a, b) => a.work.localeCompare(b.work) || (a.isComparison === b.isComparison ? 0 : a.isComparison ? -1 : 1));

  const svg = document.getElementById("conc-chart");
  svg.innerHTML = "";
  const w = 720, h = 380, margin = { top: 20, right: 16, bottom: 70, left: 50 };
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  const plotW = w - margin.left - margin.right, plotH = h - margin.top - margin.bottom;
  const maxHHI = Math.max(1, ...rows.map((r) => r.hhi)) * 1.1;
  const barW = plotW / Math.max(rows.length, 1) * 0.6;
  const step = plotW / Math.max(rows.length, 1);

  for (let t = 0; t <= 4; t++) {
    const v = (maxHHI / 4) * t;
    const y = margin.top + plotH - (v / maxHHI) * plotH;
    svg.appendChild(svgEl("line", { x1: margin.left, x2: w - margin.right, y1: y, y2: y, stroke: COLORS.grid, "stroke-width": 1 }));
    const lbl = svgEl("text", { x: margin.left - 8, y: y + 3, "text-anchor": "end", "font-size": 10, fill: COLORS.muted });
    lbl.textContent = v.toFixed(2);
    svg.appendChild(lbl);
  }

  rows.forEach((r, i) => {
    const x = margin.left + i * step + (step - barW) / 2;
    const barH = (r.hhi / maxHHI) * plotH;
    svg.appendChild(svgEl("rect", { x, y: margin.top + plotH - barH, width: barW, height: Math.max(barH, 0),
      fill: r.isComparison ? COLORS.blue : COLORS.aqua }));
    const lbl1 = svgEl("text", { x: x + barW / 2, y: h - margin.bottom + 16, "text-anchor": "middle", "font-size": 10, fill: COLORS.ink, transform: `rotate(0)` });
    lbl1.textContent = WORK_LABEL[r.work] || r.work;
    svg.appendChild(lbl1);
    const lbl2 = svgEl("text", { x: x + barW / 2, y: h - margin.bottom + 30, "text-anchor": "middle", "font-size": 9, fill: COLORS.muted });
    lbl2.textContent = r.focus_label.replace(" (comparison)", " (base)").replace(" (famous)", "");
    svg.appendChild(lbl2);
    const nlbl = svgEl("text", { x: x + barW / 2, y: margin.top + plotH - barH - 6, "text-anchor": "middle", "font-size": 9, fill: COLORS.muted });
    nlbl.textContent = r.nCensored > 0 ? `n=${r.n} (${r.nCensored}<1,000)` : `n=${r.n}`;
    svg.appendChild(nlbl);
  });

  const ylabel = svgEl("text", { x: 14, y: margin.top + plotH / 2, "text-anchor": "middle", "font-size": 10, fill: COLORS.muted,
    transform: `rotate(-90, 14, ${margin.top + plotH / 2})` });
  ylabel.textContent = "HHI (within filtered sample)";
  svg.appendChild(ylabel);

  let legend = document.querySelector("#piece-concentration .legend");
  if (!legend) {
    legend = document.createElement("div");
    legend.className = "legend";
    document.getElementById("piece-concentration").insertBefore(legend, document.getElementById("conc-table"));
  }
  legend.innerHTML = `
    <span><span class="legend-swatch" style="background:${COLORS.blue}"></span>comparison (ordinary movement)</span>
    <span><span class="legend-swatch" style="background:${COLORS.aqua}"></span>famous movement</span>`;

  const table = document.getElementById("conc-table");
  table.innerHTML = `<table><thead><tr><th>Work</th><th>Group</th><th>n</th><th>HHI</th><th>Gini</th></tr></thead><tbody>
    ${rows.map((r) => `<tr><td>${WORK_LABEL[r.work] || r.work}</td><td>${r.focus_label}</td><td>${r.n}</td><td>${r.hhi.toFixed(3)}</td><td>${isNaN(r.gini) ? "—" : r.gini.toFixed(3)}</td></tr>`).join("")}
  </tbody></table>`;
}

/* ---------------- Piece 4: track-split calculator ---------------- */
function initCalculator(movements) {
  const groups = groupBySonata(movements);
  const select = document.getElementById("calc-work");
  fillSonataSelect(select, groups);
  const render = () => renderCalculator(groups.find((g) => String(g.sonata_no) === select.value));
  select.addEventListener("change", render);
  render();
}

function renderCalculator(group) {
  const out = document.getElementById("calc-output");
  const movements = group.movements;
  const totalDuration = movements.reduce((a, m) => a + m.duration_s, 0);
  const streamableMovements = movements.filter((m) => m.duration_s >= 30);
  out.innerHTML = `
    <p class="calc-summary">One complete listen of ${sonataLabel(group)} (${fmtMMSS(totalDuration)}) is split into
      <strong>${movements.length}</strong> movement-tracks on Spotify, of which <strong>${streamableMovements.length}</strong>
      individually cross the 30-second royalty-eligible threshold &mdash; so one listen can register as up to
      <strong>${streamableMovements.length}</strong> separate streams, not 1.</p>
    <table class="calc-table"><thead><tr><th>Movement</th><th>Duration</th><th>Counts as a stream (&ge;30s)?</th></tr></thead><tbody>
    ${movements.map((m) => `<tr><td>${romanOnly(m.movement_title)}</td><td>${fmtMMSS(m.duration_s)}</td><td>${m.duration_s >= 30 ? "Yes" : "No"}</td></tr>`).join("")}
    </tbody></table>`;
}

/* ---------------- audio clip (enabled once index.html sets a real src) ---------------- */
function initAudio() {
  const btn = document.getElementById("audio-play");
  const audio = document.getElementById("audio-clip");
  if (!audio.currentSrc && !audio.getAttribute("src")) return; // no clip added yet -- stays disabled
  btn.disabled = false;
  btn.addEventListener("click", () => { audio.paused ? audio.play() : audio.pause(); });
  audio.addEventListener("play", () => { btn.textContent = "⏸"; btn.setAttribute("aria-label", "Pause audio clip"); });
  audio.addEventListener("pause", () => { btn.textContent = "▶"; btn.setAttribute("aria-label", "Play audio clip"); });
  audio.addEventListener("ended", () => { btn.textContent = "▶"; });
}

/* ---------------- boot ---------------- */
async function main() {
  const [movements, barSteps, steps, conc, concSummary, recordings, floorCheck, baseline, modelSummary] = await Promise.all([
    fetchJSON("data/movements.json"), fetchJSON("data/barenboim_steps.json"), fetchJSON("data/steps.json"),
    fetchJSON("data/concentration.json"), fetchJSON("data/concentration_summary.json"),
    fetchJSON("data/recordings.json"), fetchJSON("data/floor_check.json"),
    fetchJSON("data/baseline.json"), fetchJSON("data/model_summary.json"),
  ]);
  initFunnel(movements, baseline);
  initStepsChart(barSteps, baseline);
  initConcentration(conc, concSummary);
  initCalculator(movements);
  initAudio();

  document.querySelectorAll(".table-toggle").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = document.getElementById(btn.dataset.target);
      target.hidden = !target.hidden;
      btn.textContent = target.hidden ? "Table view" : "Hide table";
    });
  });
}
main().catch((err) => {
  console.error(err);
  document.body.insertAdjacentHTML("afterbegin",
    `<p style="background:#fbe3e3;color:#7a1f1f;padding:1rem;margin:0">Couldn't load site data: ${err.message}. If you're viewing this file directly, run it through a local server instead (data/ fetches need http://, not file://).</p>`);
});
