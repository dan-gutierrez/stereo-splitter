import numpy as np
import pytest

from conftest import SR, sine, stereo
from core import analysis, dsp, effects

TONE = sine(220, 30, 0.4)


@pytest.mark.parametrize("mode", ["center", "hard_left", "hard_right", "wide", "autopan"])
def test_modes_return_stereo_float32(mode):
    out = dsp.apply_mode(TONE[: SR * 2], SR, mode)
    assert out.shape == (SR * 2, 2) and out.dtype == np.float32


def test_unknown_mode_is_refused():
    with pytest.raises(ValueError):
        dsp.apply_mode(TONE[:SR], SR, "sideways")


def test_wide_delays_the_right_speaker():
    click = np.zeros(SR, np.float32)
    click[0] = 1.0
    out = dsp.apply_mode(click, SR, "wide", haas_ms=20)
    assert np.argmax(out[:, 0]) == 0
    assert np.argmax(out[:, 1]) == round(SR * 0.020)


def test_wide_survives_a_stem_shorter_than_the_delay():
    out = dsp.apply_mode(TONE[:100], SR, "wide", haas_ms=35)
    assert out.shape == (100, 2) and not out[:, 1].any()


def test_8d_moves_between_speakers_and_keeps_a_tail():
    out = dsp.apply_mode(TONE[: SR * 10], SR, "eightd", rate_hz=0.2, depth=1.0)
    assert len(out) > SR * 10, "8D is missing its reverb tail"
    ratios = [analysis.rms(out[i : i + SR, 0]) / (analysis.rms(out[i : i + SR, 1]) + 1e-9)
              for i in range(0, SR * 9, SR)]
    assert max(ratios) > 2.0 and min(ratios) < 0.5, f"orbit not audible: {ratios}"


def test_reverb_tail_scales_with_amount():
    click = np.zeros((SR, 2), np.float32)
    click[0] = 1.0
    full = effects.apply_reverb(click, SR, 1.0)[SR // 2 :]
    half = effects.apply_reverb(click, SR, 0.5)[SR // 2 :]
    assert analysis.rms(full) > 1e-4
    assert np.abs(half).max() < np.abs(full).max()


def test_slowed_changes_length():
    x = stereo(TONE[: SR * 4])
    assert abs(len(effects.change_speed(x, 0.8)) / len(x) - 1.25) < 0.01
    assert len(effects.change_speed(x, 1.0)) == len(x)


def test_loudness_match_and_limiter():
    x = stereo(TONE[: SR * 4])
    matched = effects.match_loudness(x * 0.5, analysis.rms(x))
    assert abs(analysis.rms(matched) / analysis.rms(x) - 1) < 0.05
    assert np.abs(effects.soft_limit(x * 5)).max() <= 0.986
    assert np.allclose(effects.soft_limit(x * 0.5), x * 0.5), "limiter colors quiet audio"


@pytest.mark.parametrize("bpm", [72, 93, 100, 120, 128, 174])
def test_bpm_is_precise_enough_for_tempo_sync(bpm):
    clicks = np.zeros(SR * 30, np.float32)
    burst = np.random.default_rng(1).standard_normal(200).astype(np.float32)
    for beat in np.arange(0, 29.9, 60 / bpm):
        i = int(beat * SR)
        clicks[i : i + 200] = burst
    found = analysis.estimate_bpm(stereo(clicks), SR)
    assert found is not None and abs(found - bpm) < 0.3, f"{bpm} BPM measured as {found}"


def test_bpm_of_silence_is_unknown():
    assert analysis.estimate_bpm(np.zeros((SR * 5, 2), np.float32), SR) is None


def test_mono_metrics():
    left = TONE[:SR]
    same = analysis.mono_metrics(np.stack([left, left], 1))
    assert same["correlation"] > 0.99 and abs(same["mono_loss_db"]) < 0.1
    opposite = analysis.mono_metrics(np.stack([left, -left], 1))
    assert opposite["correlation"] < -0.99 and opposite["mono_loss_db"] < -30


def test_best_window_finds_the_loud_section():
    song = np.zeros((SR * 30, 2), np.float32)
    song[SR * 18 : SR * 23] = 0.8
    start, length = analysis.best_window(song, SR, 20.0)
    assert start <= SR * 18 < start + length
