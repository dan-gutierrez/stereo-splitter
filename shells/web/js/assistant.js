/* The chat panel: plain words in, settings on the mixer out. */

import { applyMixDocument, mixDocument } from "./mixer.js";
import { render } from "./result.js";
import { state } from "./state.js";
import { $, postJSON, request } from "./ui.js";

let history = [];
let health = null;
let checking = false;
let busy = false;

const ready = () => Boolean(health && health.available && health.model_pulled);

function updateControls() {
  $("chatInput").disabled = $("chatSend").disabled = !ready() || busy;
}

function showHealth() {
  const model = (health && health.model) || "<model>";
  let color = "var(--muted)";
  let text = "Ollama not detected. Install it from ollama.com, then run: ollama pull " + model;
  if (ready()) {
    color = "var(--success)";
    text = model;
  } else if (health && health.available) {
    color = "var(--warning)";
    text = "Model not installed. Run: ollama pull " + model;
  }
  $("chatDot").style.background = color;
  $("chatStatus").textContent = text;
  updateControls();
}

export async function checkHealth() {
  if (checking) return;
  checking = true;
  health = await request("/chat/health").catch(() => null);
  checking = false;
  showHealth();
}

function bubble(role, text) {
  const el = document.createElement("div");
  el.className = "chat-msg " + role;
  el.textContent = text;
  $("chatLog").appendChild(el);
  $("chatLog").scrollTop = $("chatLog").scrollHeight;
  return el;
}

function typingBubble() {
  const el = bubble("assistant", "");
  el.innerHTML = '<span class="chat-typing"><i></i><i></i><i></i></span>';
  return el;
}

function setInput(text) {
  $("chatInput").value = text;
  $("chatInput").style.height = "auto";
  $("chatInput").style.height = Math.min($("chatInput").scrollHeight, 76) + "px";
}

async function send() {
  const text = $("chatInput").value.trim();
  if (!text || busy || !state.jobId || !ready()) return;
  const session = state.session;
  history.push({ role: "user", content: text });
  $("chatEmpty").hidden = true;
  bubble("user", text);
  setInput("");
  const typing = typingBubble();
  busy = true;
  updateControls();
  try {
    const answer = await postJSON("/chat/" + state.jobId, { messages: history.slice(-12), settings: mixDocument() });
    if (state.session !== session) return;
    history.push({ role: "assistant", content: answer.reply });
    typing.remove();
    bubble("assistant", answer.reply);
    if (answer.settings) applyMixDocument(answer.settings);
    if (answer.action !== "none") render(answer.action);
  } catch (error) {
    if (state.session !== session) return;
    typing.remove();
    bubble("assistant error", error.message);
  } finally {
    if (state.session === session) {
      busy = false;
      updateControls();
    }
  }
}

export function resetAssistant() {
  history = [];
  busy = false;
  $("chatLog").querySelectorAll(".chat-msg").forEach((el) => el.remove());
  $("chatEmpty").hidden = false;
  setInput("");
  updateControls();
}

$("chatSend").addEventListener("click", send);
$("chatInput").addEventListener("input", () => setInput($("chatInput").value));
$("chatInput").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(); }
});
$("chatRow").addEventListener("pointerdown", () => {
  /* Disabled controls let clicks through to the row: look for Ollama again. */
  if (!ready() && !busy) checkHealth();
});
$("chatEmpty").querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    setInput(chip.textContent);
    if (!$("chatInput").disabled) $("chatInput").focus();
  });
});
