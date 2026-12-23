/* Start here: the three screens, uploading a song and waiting for its stems. */

import { checkHealth, resetAssistant } from "./assistant.js";
import { FILE_TYPES, HINTS } from "./constants.js";
import { isNumber } from "./format.js";
import { loadTrack } from "./mixer.js";
import { resetResult } from "./result.js";
import { state } from "./state.js";
import { $, animateIn, hideError, request, showError, toast } from "./ui.js";

const POLL_MS = 2500;
const HINT_MS = 3600;
let pollTimer = null;
let hintTimer = null;

/* ---------- screens ---------- */

function show(screen) {
  for (const id of ["landing", "separating", "mixer"]) $(id).hidden = id !== screen;
  animateIn($(screen));
  window.scrollTo({ top: 0 });
}

const forget = (jobId) => request("/cleanup/" + jobId, { method: "POST" }).catch(() => {});

/* Back to the first screen. Also stops a separation that is still running. */
function reset() {
  state.session += 1;
  clearTimeout(pollTimer);
  clearInterval(hintTimer);
  if (state.jobId) forget(state.jobId);
  state.jobId = null;
  resetResult();
  resetAssistant();
  hideError();
  show("landing");
}

function fail(message) {
  reset();
  showError(message);
}

/* ---------- upload ---------- */

async function upload(file) {
  hideError();
  if (!FILE_TYPES.test(file.name)) {
    showError(`"${file.name}" is not a supported format. Use MP3, WAV, FLAC, M4A, AAC, OGG or AIFF.`);
    return;
  }
  reset();
  const session = state.session;
  $("sepName").textContent = file.name;
  showProgress(null);
  startHints();
  show("separating");

  const form = new FormData();
  form.append("file", file);
  try {
    const job = await request("/upload", { method: "POST", body: form });
    if (state.session !== session) { forget(job.job_id); return; }
    state.jobId = job.job_id;
    await poll(session, job.state === "ready");
  } catch (error) {
    if (state.session === session) fail(error.message);
  }
}

async function poll(session, cached = false) {
  let status = null;
  try {
    status = await request("/status/" + state.jobId);
  } catch (error) {
    if (state.session !== session) return;
    if (error.status === 404) { fail("The server no longer knows this song. Please drop it in again."); return; }
    /* anything else is a hiccup: ask again below */
  }
  if (state.session !== session) return;
  if (status && status.state === "error") { fail(status.error || "Separation failed."); return; }
  if (status && status.state === "ready") { enterMixer(status, cached); return; }
  if (status) showProgress(status.progress);
  pollTimer = setTimeout(poll, POLL_MS, session);
}

function enterMixer(status, cached) {
  clearInterval(hintTimer);
  loadTrack(status);
  checkHealth();
  show("mixer");
  if (cached) toast("Loaded from cache");
}

/* ---------- progress ---------- */

function showProgress(percent) {
  const known = isNumber(percent);
  $("sepBar").classList.toggle("indet", !known);
  $("sepFill").style.width = known ? percent + "%" : "";
  $("sepPct").textContent = known ? Math.round(percent) + "%" : "";
}

function startHints() {
  const hint = $("sepHint");
  let i = 0;
  hint.textContent = HINTS[0];
  hint.style.opacity = "1";
  hintTimer = setInterval(() => {
    hint.style.opacity = "0";
    setTimeout(() => {
      i = (i + 1) % HINTS.length;
      hint.textContent = HINTS[i];
      hint.style.opacity = "1";
    }, 300);
  }, HINT_MS);
}

/* ---------- wiring ---------- */

const dropzone = $("dropzone");
const fileInput = $("fileInput");

dropzone.addEventListener("click", () => fileInput.click());
fileInput.addEventListener("click", (e) => e.stopPropagation());
dropzone.addEventListener("keydown", (e) => {
  if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fileInput.click(); }
});
fileInput.addEventListener("change", () => {
  const [file] = fileInput.files;
  fileInput.value = "";   // so the same file can be chosen again after an error
  if (file) upload(file);
});

/* Anywhere else on the page a dropped file would replace the page itself. */
document.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropzone.classList.toggle("hover", dropzone.contains(e.target));
});
document.addEventListener("dragleave", (e) => {
  if (!e.relatedTarget) dropzone.classList.remove("hover");
});
document.addEventListener("drop", (e) => {
  e.preventDefault();
  dropzone.classList.remove("hover");
  if (!$("landing").hidden && e.dataTransfer.files.length) upload(e.dataTransfer.files[0]);
});

$("cancelBtn").addEventListener("click", reset);
$("newSongBtn").addEventListener("click", reset);

/* ---------- start ---------- */

function buildWave() {
  const bars = 41;
  for (let i = 0; i < bars; i++) {
    const x = i / (bars - 1);
    const bar = document.createElement("i");
    bar.style.height = Math.round(14 + 64 * Math.sin(Math.PI * x) ** 0.7 * (0.75 + 0.25 * Math.random())) + "px";
    bar.style.animationDelay = (2.6 * x - 2.6).toFixed(2) + "s";
    $("landingWave").appendChild(bar);
  }
}

async function loadConfig() {
  const config = await request("/config").catch(() => ({}));
  document.documentElement.classList.toggle("no-ffmpeg", !config.ffmpeg);
  if (!config.device) return;
  $("deviceBadge").hidden = false;
  $("deviceText").textContent = { mps: "Apple GPU", cuda: "GPU" }[config.device] || "CPU";
  $("deviceDot").style.background = config.device === "cpu" ? "var(--warning)" : "var(--success)";
}

buildWave();
loadConfig();
show("landing");
