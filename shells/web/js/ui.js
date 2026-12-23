/* Small page helpers shared by every part. */

export const $ = (id) => document.getElementById(id);

/* Replay the entrance animation. */
export function animateIn(el) {
  el.classList.remove("enter");
  void el.offsetWidth;
  el.classList.add("enter");
}

export function showError(message) {
  $("errorText").textContent = message;
  $("errorBanner").hidden = false;
  animateIn($("errorBanner"));
}
export function hideError() { $("errorBanner").hidden = true; }

let toastTimer = null;
export function toast(message) {
  const el = $("toast");
  el.textContent = message;
  el.hidden = false;
  requestAnimationFrame(() => el.classList.add("show"));
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    el.classList.remove("show");
    toastTimer = setTimeout(() => { el.hidden = true; }, 320);
  }, 2400);
}

/* Color the part of a slider left of the thumb. */
export function paintSlider(slider) {
  const min = parseFloat(slider.min), max = parseFloat(slider.max);
  slider.style.setProperty("--p", ((parseFloat(slider.value) - min) / (max - min)) * 100 + "%");
}

/* Move a segmented control to one of its buttons. */
export function selectSegment(seg, index) {
  seg.style.setProperty("--i", index);
  seg.querySelectorAll("button").forEach((b, i) => b.setAttribute("aria-pressed", String(i === index)));
}

export function download(url) {
  const a = document.createElement("a");
  a.href = url;
  a.download = "";
  document.body.appendChild(a);
  a.click();
  a.remove();
}

/* fetch → JSON. Throws an Error with the server's own message when it fails. */
export async function request(url, options) {
  const response = await fetch(url, options);
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(body.error || `Request failed (${response.status}).`);
    error.status = response.status;
    throw error;
  }
  return body;
}

export const postJSON = (url, body) => request(url, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body)
});
