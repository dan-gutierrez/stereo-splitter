"""The Mix Document: ranges, defaults, and cleaning of incoming settings.

`schema/mix_document.schema.json` is the published contract. The numbers here
must match it; `tests/test_mix_document.py` fails when they drift apart.
"""

from __future__ import annotations

import math

MODES = ("center", "hard_left", "hard_right", "wide", "autopan", "eightd")

STEM_LIMITS = {
    "gain_db": (-24.0, 6.0),
    "haas_ms": (5.0, 35.0),
    "rate_hz": (0.05, 4.0),
    "depth": (0.0, 1.0),
    "sync_beats": (0.25, 64.0),
}
GLOBAL_LIMITS = {
    "speed": (0.65, 1.2),
    "reverb": (0.0, 1.0),
}
STEM_DEFAULTS = {
    "mode": "center",
    "gain_db": 0.0,
    "haas_ms": 18.0,
    "rate_hz": 0.25,
    "depth": 1.0,
    "sync_beats": None,
}
GLOBAL_DEFAULTS = {"speed": 1.0, "reverb": 0.0, "loudness_match": True}


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def _number(value):
    """A finite float, or None when the value is not one."""
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def _pick(key: str, limits: tuple, default, *sources: dict):
    """First usable number for `key` in `sources`, clamped into range."""
    for source in sources:
        value = _number(source.get(key))
        if value is not None:
            return min(limits[1], max(limits[0], value))
    return default


def _pick_sync(wanted: dict, current: dict):
    # null means "no tempo sync", so a present key wins even when it is null.
    source = wanted if "sync_beats" in wanted else current
    value = _number(source.get("sync_beats"))
    if value is None or value <= 0:
        return None
    lo, hi = STEM_LIMITS["sync_beats"]
    return min(hi, max(lo, value))


def _pick_mode(wanted: dict, current: dict) -> str:
    for source in (wanted, current):
        if source.get("mode") in MODES:
            return source["mode"]
    return STEM_DEFAULTS["mode"]


def unknown_modes(settings, stems: list) -> list:
    """Modes in `settings` that the renderer does not know."""
    wanted = _dict(_dict(settings).get("stems"))
    modes = [_dict(wanted.get(name)).get("mode") for name in stems]
    return [m for m in modes if m is not None and m not in MODES]


def normalize(settings, stems: list, current=None) -> dict:
    """A complete, in-range settings object for `stems`.

    Missing or unusable values come from `current`, then from the defaults.
    Any input is safe: nothing here raises.
    """
    wanted, base = _dict(settings), _dict(current)
    wanted_stems, base_stems = _dict(wanted.get("stems")), _dict(base.get("stems"))
    wanted_global, base_global = _dict(wanted.get("global")), _dict(base.get("global"))

    out = {"stems": {}, "global": {}}
    for name in stems:
        w, b = _dict(wanted_stems.get(name)), _dict(base_stems.get(name))
        stem = {"mode": _pick_mode(w, b)}
        for key in ("gain_db", "haas_ms", "rate_hz", "depth"):
            stem[key] = _pick(key, STEM_LIMITS[key], STEM_DEFAULTS[key], w, b)
        stem["sync_beats"] = _pick_sync(w, b)
        out["stems"][name] = stem

    for key, limits in GLOBAL_LIMITS.items():
        out["global"][key] = _pick(key, limits, GLOBAL_DEFAULTS[key], wanted_global, base_global)
    for source in (wanted_global, base_global, GLOBAL_DEFAULTS):
        if isinstance(source.get("loudness_match"), bool):
            out["global"]["loudness_match"] = source["loudness_match"]
            break
    return out
