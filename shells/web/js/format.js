/* Numbers to text. No page access here. */

export const isNumber = (v) => typeof v === "number" && isFinite(v);
export const capitalize = (s) => s.charAt(0).toUpperCase() + s.slice(1);

export function time(seconds) {
  const s = Math.max(0, Math.floor(seconds));   // whole seconds, like the audio player
  return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
}

export function decibels(v) {
  const size = Math.abs(v);
  const sign = v < 0 ? "−" : v > 0 ? "+" : "";
  return sign + size.toFixed(size % 1 === 0 ? 0 : 1) + " dB";
}

export const correlation = (c) => (c < 0 ? "−" : "+") + Math.abs(c).toFixed(2);

export function speed(v) {
  const pct = Math.round(v * 100);
  return pct === 100 ? "100% · Normal" : pct + "%";
}

const PARAMS = {
  haas: (v) => v + " ms",
  apRate: (v) => Math.round(v * 100) / 100 + " Hz",
  edRate: (v) => (1 / v).toFixed(1) + " s / orbit",
  depth: (v) => Math.round(v * 100) + "%",
  gain: decibels
};
export const param = (name, v) => PARAMS[name](v);
