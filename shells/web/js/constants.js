/* Fixed choices, wording and icons. Ranges must match schema/mix_document.schema.json. */

export const MODES = [
  ["center", "Center"],
  ["wide", "Wide"],
  ["hard_left", "Left"],
  ["hard_right", "Right"],
  ["autopan", "Auto-pan"],
  ["eightd", "8D"]
];

/* Tempo-sync choices: [beats per sweep or orbit, label]. null = free rate in Hz. */
export const AUTOPAN_SYNC = [[null, "Free"], [4, "4"], [2, "2"], [1, "1"], [0.5, "1/2"]];
export const ORBIT_SYNC = [[null, "Free"], [16, "16"], [8, "8"], [4, "4"]];

export const STEM_ORDER = ["vocals", "drums", "bass", "other"];

export const FILE_TYPES = /\.(mp3|wav|flac|m4a|aac|ogg|aiff?)$/i;

export const HINTS = [
  "Reading the waveform",
  "Isolating vocals",
  "Finding the drums",
  "Tracing the bass line",
  "Sorting everything else",
  "Cleaning up stem edges"
];

const LINE = 'viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"';

export const ICONS = {
  vocals: `<svg ${LINE}><rect x="9" y="2.5" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0"/><path d="M12 18v3.5"/></svg>`,
  drums: `<svg ${LINE}><ellipse cx="12" cy="7.5" rx="8" ry="3.1"/><path d="M4 7.5v9c0 1.7 3.6 3.1 8 3.1s8-1.4 8-3.1v-9"/><path d="M8 10.2v8.6"/><path d="M16 10.2v8.6"/></svg>`,
  bass: `<svg ${LINE}><path d="M2.5 12c2-6.5 4.3-6.5 6.3 0s4.3 6.5 6.3 0 4.3-6.5 6.4 0"/></svg>`,
  other: '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M11 3l1.5 5 5 1.5-5 1.5-1.5 5-1.5-5-5-1.5 5-1.5z"/><path d="M18 13.5l.9 2.6 2.6.9-2.6.9-.9 2.6-.9-2.6-2.6-.9 2.6-.9z"/></svg>'
};

export const SPINNER = '<svg class="spin" viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" aria-hidden="true"><path d="M12 3a9 9 0 1 1-9 9"/></svg>';
