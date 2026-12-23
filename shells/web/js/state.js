/* What the page knows. `session` goes up whenever the song changes, so an
   answer that arrives late for an earlier song can be recognized and dropped. */

export const state = {
  session: 0,
  jobId: null,
  track: { name: "", bpm: null, duration: null, stemNames: [] },
  stems: {},   // stem name -> settings, see defaultStem() in mixer.js
  master: { speed: 1, reverb: 0, loudness: true }
};
