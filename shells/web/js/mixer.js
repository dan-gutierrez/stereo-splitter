/* The stem cards and the master effects: controls in, Mix Document out. */

import { AUTOPAN_SYNC, ICONS, MODES, ORBIT_SYNC, STEM_ORDER } from "./constants.js";
import * as format from "./format.js";
import { state } from "./state.js";
import { $, paintSlider, selectSegment } from "./ui.js";

const { isNumber } = format;

function defaultStem(name) {
  return {
    mode: name === "vocals" ? "wide" : "center",
    gain: 0,
    haas: 18,
    depth: 1,
    apRate: 0.25, apSync: null,    // auto-pan: Hz, or beats per sweep
    edRate: 0.125, edSync: null    // 8D: Hz, or beats per orbit
  };
}

const modeIndex = (mode) => Math.max(0, MODES.findIndex(([id]) => id === mode));

/* ---------- stem cards ---------- */

function sliderRow(key, label, ariaLabel, min, max, step, value) {
  return `<div class="param-row" data-row="${key}">
    <div class="p-label"><span>${label}</span><span class="val"></span></div>
    <input type="range" min="${min}" max="${max}" step="${step}" value="${value}" data-p="${key}" aria-label="${ariaLabel}">
  </div>`;
}

function syncRow(key, caption, options, value) {
  const selected = Math.max(0, options.findIndex(([beats]) => beats === value));
  const buttons = options.map(([beats, label], i) =>
    `<button type="button" data-val="${beats ?? ""}" aria-pressed="${i === selected}">${label}</button>`).join("");
  return `<div class="param-row sync-row" data-row="${key}">
    <div class="sync-left"><span class="p-title">Sync</span><span class="p-cap">${caption}</span></div>
    <div class="seg sm" data-sync="${key}" style="--n:${options.length};--i:${selected}"><span class="seg-ind"></span>${buttons}</div>
  </div>`;
}

/* Show only the rows that do something in the current mode. */
function refreshRows(card, s) {
  const hasBpm = state.track.bpm != null;
  const visible = {
    haas: s.mode === "wide",
    apRate: s.mode === "autopan" && s.apSync == null,
    apSync: s.mode === "autopan" && hasBpm,
    edRate: s.mode === "eightd" && s.edSync == null,
    edSync: s.mode === "eightd" && hasBpm,
    depth: s.mode === "autopan" || s.mode === "eightd",
    gain: true
  };
  card.querySelectorAll(".param-row").forEach((row) => {
    row.classList.toggle("hide", !visible[row.dataset.row]);
  });
}

function buildStemCard(name) {
  const s = state.stems[name];
  const title = format.capitalize(name);
  const hasBpm = state.track.bpm != null;
  const selected = modeIndex(s.mode);
  const card = document.createElement("div");
  card.className = "card";
  card.innerHTML = `
    <div class="stem-head">
      <span class="stem-icon">${ICONS[name] || ICONS.other}</span>
      <span class="stem-name">${title}</span>
    </div>
    <div class="seg mode" style="--n:${MODES.length};--i:${selected}" role="group" aria-label="${title} placement">
      <span class="seg-ind"></span>${MODES.map(([id, label], i) =>
        `<button type="button" data-mode="${id}" aria-pressed="${i === selected}">${label}</button>`).join("")}
    </div>
    <div class="params">
      ${sliderRow("haas", "Width delay", "Width delay", 5, 35, 1, s.haas)}
      ${sliderRow("apRate", "Speed", "Auto-pan speed", 0.05, 4, 0.05, s.apRate)}
      ${hasBpm ? syncRow("apSync", "beats per sweep", AUTOPAN_SYNC, s.apSync) : ""}
      ${sliderRow("edRate", "Orbit speed", "Orbit speed", 0.05, 0.5, 0.005, s.edRate)}
      ${hasBpm ? syncRow("edSync", "beats per orbit", ORBIT_SYNC, s.edSync) : ""}
      ${sliderRow("depth", "Depth", "Pan depth", 0, 1, 0.05, s.depth)}
      ${sliderRow("gain", "Volume", "Volume", -24, 6, 0.5, s.gain)}
    </div>`;

  const modeSeg = card.querySelector(".seg.mode");
  modeSeg.querySelectorAll("button").forEach((button, i) => {
    button.addEventListener("click", () => {
      s.mode = button.dataset.mode;
      selectSegment(modeSeg, i);
      refreshRows(card, s);
    });
  });

  card.querySelectorAll('input[type="range"]').forEach((slider) => {
    const update = () => {
      s[slider.dataset.p] = parseFloat(slider.value);
      paintSlider(slider);
      slider.closest(".param-row").querySelector(".val").textContent =
        format.param(slider.dataset.p, s[slider.dataset.p]);
    };
    slider.addEventListener("input", update);
    update();
  });

  card.querySelectorAll(".seg.sm").forEach((seg) => {
    seg.querySelectorAll("button").forEach((button, i) => {
      button.addEventListener("click", () => {
        s[seg.dataset.sync] = button.dataset.val === "" ? null : parseFloat(button.dataset.val);
        selectSegment(seg, i);
        refreshRows(card, s);
      });
    });
  });

  refreshRows(card, s);
  return card;
}

function drawStemCards() {
  $("stemList").replaceChildren(...state.track.stemNames.map(buildStemCard));
}

/* ---------- master effects ---------- */

function drawMaster() {
  $("speedSl").value = String(state.master.speed);
  $("reverbSl").value = String(Math.round(state.master.reverb * 100));
  $("loudCk").checked = state.master.loudness;
  labelMaster();
}

function labelMaster() {
  paintSlider($("speedSl"));
  paintSlider($("reverbSl"));
  $("speedVal").textContent = format.speed(state.master.speed);
  $("reverbVal").textContent = Math.round(state.master.reverb * 100) + "%";
}

$("speedSl").addEventListener("input", () => {
  state.master.speed = parseFloat($("speedSl").value);
  labelMaster();
});
$("reverbSl").addEventListener("input", () => {
  state.master.reverb = parseFloat($("reverbSl").value) / 100;
  labelMaster();
});
$("loudCk").addEventListener("change", () => { state.master.loudness = $("loudCk").checked; });

/* ---------- used by the rest of the page ---------- */

/* Fill the mixer for a song, from a /status answer. */
export function loadTrack(status) {
  const known = (name) => (STEM_ORDER.includes(name) ? STEM_ORDER.indexOf(name) : STEM_ORDER.length);
  state.track = {
    name: status.name || state.track.name || "Untitled",
    bpm: isNumber(status.bpm) ? status.bpm : null,
    duration: isNumber(status.duration_s) ? status.duration_s : null,
    stemNames: [...status.stems].sort((a, b) => known(a) - known(b))
  };
  state.stems = Object.fromEntries(state.track.stemNames.map((name) => [name, defaultStem(name)]));
  state.master = { speed: 1, reverb: 0, loudness: true };

  $("trackName").textContent = state.track.name;
  $("trackDur").hidden = state.track.duration == null;
  $("trackDur").textContent = state.track.duration == null ? "" : format.time(state.track.duration);
  $("bpmBadge").hidden = state.track.bpm == null;
  $("bpmBadge").textContent = state.track.bpm == null ? "" : Math.round(state.track.bpm) + " BPM";
  drawStemCards();
  drawMaster();
}

/* The current controls as a Mix Document. */
export function mixDocument() {
  const stems = {};
  for (const [name, s] of Object.entries(state.stems)) {
    stems[name] = {
      mode: s.mode,
      gain_db: s.gain,
      haas_ms: s.haas,
      rate_hz: s.mode === "eightd" ? s.edRate : s.apRate,
      depth: s.depth,
      sync_beats: s.mode === "autopan" ? s.apSync : s.mode === "eightd" ? s.edSync : null
    };
  }
  return {
    stems,
    global: {
      speed: state.master.speed,
      reverb: state.master.reverb,
      loudness_match: state.master.loudness
    }
  };
}

/* The assistant may ask for any number of beats; the page offers a few.
   Without a known tempo there is nothing to sync to. */
function nearestSync(options, beats) {
  if (!isNumber(beats) || state.track.bpm == null) return null;
  const choices = options.map(([value]) => value).filter((value) => value !== null);
  const distance = (value) => Math.abs(Math.log2(value / beats));
  return choices.reduce((best, value) => (distance(value) < distance(best) ? value : best));
}

/* Put a Mix Document from the assistant on the controls. */
export function applyMixDocument(doc) {
  for (const [name, wanted] of Object.entries(doc.stems || {})) {
    const s = state.stems[name];
    if (!s || !wanted) continue;
    if (typeof wanted.mode === "string") s.mode = wanted.mode;
    if (isNumber(wanted.gain_db)) s.gain = wanted.gain_db;
    if (isNumber(wanted.haas_ms)) s.haas = wanted.haas_ms;
    if (isNumber(wanted.depth)) s.depth = wanted.depth;
    if (s.mode === "eightd") {
      if (isNumber(wanted.rate_hz)) s.edRate = wanted.rate_hz;
      if ("sync_beats" in wanted) s.edSync = nearestSync(ORBIT_SYNC, wanted.sync_beats);
    } else if (s.mode === "autopan") {
      if (isNumber(wanted.rate_hz)) s.apRate = wanted.rate_hz;
      if ("sync_beats" in wanted) s.apSync = nearestSync(AUTOPAN_SYNC, wanted.sync_beats);
    }
  }
  const master = doc.global || {};
  if (isNumber(master.speed)) state.master.speed = master.speed;
  if (isNumber(master.reverb)) state.master.reverb = master.reverb;
  if (typeof master.loudness_match === "boolean") state.master.loudness = master.loudness_match;
  drawStemCards();
  drawMaster();
}
