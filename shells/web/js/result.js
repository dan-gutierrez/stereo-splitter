/* Rendering, the result card and the downloads. */

import { SPINNER } from "./constants.js";
import * as format from "./format.js";
import { mixDocument } from "./mixer.js";
import { state } from "./state.js";
import { $, animateIn, download, hideError, postJSON, selectSegment, showError } from "./ui.js";

const { isNumber } = format;
let busy = false;
let stemFormat = "wav";

/* ---------- render ---------- */

function setBusy(kind) {
  busy = kind != null;
  $("previewBtn").disabled = busy;
  $("renderBtn").disabled = busy;
  $("previewBtn").innerHTML = kind === "preview" ? SPINNER + " Rendering…" : "Preview 20s";
  $("renderBtn").innerHTML = kind === "full" ? SPINNER + " Rendering…" : "Render full song";
}

export async function render(kind) {
  if (busy || !state.jobId) return;
  hideError();
  closeMenu();
  const session = state.session;
  setBusy(kind);
  try {
    const answer = await postJSON("/render/" + state.jobId, { ...mixDocument(), preview: kind === "preview" });
    if (state.session === session) showResult(answer, kind);
  } catch (error) {
    if (state.session === session) showError(error.message);
  } finally {
    if (state.session === session) setBusy(null);
  }
}

/* ---------- result card ---------- */

function monoVerdict(lossDb) {
  if (lossDb >= -3) return ["ok", "Mono-safe"];
  if (lossDb >= -6) return ["warn", "Some mono loss"];
  return ["bad", "Collapses in mono"];
}

function showMono(mono) {
  $("monoRow").hidden = !isNumber(mono.mono_loss_db);
  if ($("monoRow").hidden) return;
  const [level, label] = monoVerdict(mono.mono_loss_db);
  $("monoRow").className = "mono-row " + level;
  $("monoLabel").textContent = label;
  const details = [format.decibels(mono.mono_loss_db) + " when summed to mono"];
  if (isNumber(mono.correlation)) details.push("correlation " + format.correlation(mono.correlation));
  $("monoCap").textContent = details.join(" · ");
}

function showResult(answer, kind) {
  $("resultKind").textContent = kind === "preview" ? "Preview" : "Full render";
  $("resultMeta").textContent =
    format.time(answer.duration_s) + " · peak " + format.decibels(answer.peak_db);

  const url = (fmt) => `${answer.url}?fmt=${fmt}&t=${Date.now()}`;   // t: never play an old render
  $("player").src = url("wav");
  $("dlWav").href = url("wav");
  $("dlMp3").href = url("mp3");
  showMono(answer.mono);

  $("resultCard").hidden = false;
  animateIn($("resultCard"));
  $("resultCard").scrollIntoView({ behavior: "smooth", block: "nearest" });
}

export function resetResult() {
  setBusy(null);
  $("resultCard").hidden = true;
  $("player").pause();
  $("player").removeAttribute("src");
  $("player").load();
  chooseStemFormat("wav");
  closeMenu();
}

/* ---------- stems menu ---------- */

function setMenu(open) {
  $("stemsMenu").hidden = !open;
  $("stemsBtn").setAttribute("aria-expanded", String(open));
}
const closeMenu = () => setMenu(false);

function chooseStemFormat(fmt) {
  stemFormat = fmt;
  const buttons = [...$("fmtSeg").querySelectorAll("button")];
  selectSegment($("fmtSeg"), buttons.findIndex((b) => b.dataset.fmt === fmt));
}

$("previewBtn").addEventListener("click", () => render("preview"));
$("renderBtn").addEventListener("click", () => render("full"));
$("stemsBtn").addEventListener("click", () => setMenu($("stemsMenu").hidden));
document.addEventListener("pointerdown", (e) => {
  if (!$("stemsMenu").contains(e.target) && !$("stemsBtn").contains(e.target)) closeMenu();
});
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape" || $("stemsMenu").hidden) return;
  closeMenu();
  $("stemsBtn").focus();
});
$("fmtSeg").querySelectorAll("button").forEach((b) => {
  b.addEventListener("click", () => chooseStemFormat(b.dataset.fmt));
});
$("stemsMenu").querySelectorAll(".item").forEach((b) => {
  b.addEventListener("click", () => {
    download(`/stem/${state.jobId}/${b.dataset.name}?fmt=${stemFormat}`);
    closeMenu();
  });
});
