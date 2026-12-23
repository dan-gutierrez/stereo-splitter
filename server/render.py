"""Turn stems plus a Mix Document into finished audio."""

from __future__ import annotations

import numpy as np

from core import analysis, dsp, effects

from .jobs import sum_stems

PREVIEW_S = 20.0


def render_mix(stems: dict, sr: int, settings: dict, bpm=None, ref_rms: float = 0.0,
               preview: bool = False) -> np.ndarray:
    """`settings` must be complete and in range: see core.mix_document.normalize."""
    if preview:
        source = stems.get("vocals", next(iter(stems.values())))
        start, length = analysis.best_window(source, sr, PREVIEW_S)
        stems = {name: audio[start : start + length] for name, audio in stems.items()}
        # Compare the excerpt with the same excerpt of the original. Against the
        # whole song, a loud chorus would be turned down.
        ref_rms = analysis.rms(sum_stems(stems))

    placed, gains = [], []
    for name, audio in stems.items():
        s = settings["stems"][name]
        rate_hz = s["rate_hz"]
        if s["sync_beats"] and bpm:
            rate_hz = (bpm / 60.0) / s["sync_beats"]
        placed.append(dsp.apply_mode(audio, sr, mode=s["mode"], haas_ms=s["haas_ms"],
                                     rate_hz=rate_hz, depth=s["depth"]))
        gains.append(s["gain_db"])

    master = settings["global"]
    out = dsp.mix(placed, gains)
    out = effects.change_speed(out, master["speed"])
    out = effects.apply_reverb(out, sr, master["reverb"])
    if master["loudness_match"]:
        out = effects.match_loudness(out, ref_rms)
    return effects.soft_limit(out)
