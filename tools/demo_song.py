"""Write a short demo song made of sine waves and noise. No recording is used.

    python tools/demo_song.py demo-song.wav
"""

import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

SR = 44100
BPM = 96
BARS = 14
BEAT = 60 / BPM
CHORDS = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]  # Am F C G, as MIDI notes
TUNE = [69, 72, 71, 69, 65, 69, 67, 65, 64, 67, 72, 71, 71, 69, 67, 62]


def hz(note):
    return 440.0 * 2 ** ((note - 69) / 12)


def tone(freq, seconds, partials, attack=0.02, release=0.08, vibrato=0.0):
    t = np.arange(int(SR * seconds)) / SR
    phase = 2 * np.pi * freq * t + vibrato * np.sin(2 * np.pi * 5.2 * t)
    out = sum(level * np.sin((i + 1) * phase) for i, level in enumerate(partials))
    fade = np.minimum(1, np.minimum(t / attack, (t[-1] - t) / release))
    return out * np.clip(fade, 0, 1)


def add(track, sound, beat, level):
    start = int(beat * BEAT * SR)
    end = min(len(track), start + len(sound))
    track[start:end] += level * sound[: end - start]


def make_stems():
    rng = np.random.default_rng(4)
    n = int(BARS * 4 * BEAT * SR)
    stems = {name: np.zeros(n) for name in ("vocals", "drums", "bass", "other")}
    t = np.arange(int(0.3 * SR)) / SR
    kick = np.sin(2 * np.pi * (48 * t + 9 * (1 - np.exp(-t * 30)))) * np.exp(-t * 14)
    snare = (rng.standard_normal(len(t)) * 0.7 + np.sin(2 * np.pi * 185 * t)) * np.exp(-t * 22)
    high = signal.butter(4, 7000, "high", fs=SR, output="sos")
    hat = signal.sosfilt(high, rng.standard_normal(len(t))) * np.exp(-t * 70)

    for bar in range(BARS):
        beat, chord = bar * 4, CHORDS[bar % 4]
        for note in chord:
            pad = tone(hz(note), 4 * BEAT, [1, 0.5, 0.33, 0.2, 0.1], attack=0.3, release=0.5)
            add(stems["other"], pad, beat, 0.07)
        for step in range(8):
            add(stems["bass"], tone(hz(chord[0] - 24), BEAT * 0.45, [1, 0.5, 0.2]), beat + step / 2, 0.22)
            if bar >= 2:
                add(stems["drums"], hat, beat + step / 2, 0.12)
        if bar >= 2:
            for on in (0, 2):
                add(stems["drums"], kick, beat + on, 0.6)
                add(stems["drums"], snare, beat + on + 1, 0.22)
        if bar >= 4:
            for i in range(4):
                sung = tone(hz(TUNE[(bar * 4 + i) % 16]), BEAT * 0.95,
                            [1, 0.7, 0.5, 0.45, 0.2, 0.1], attack=0.05, vibrato=0.25)
                add(stems["vocals"], sung, beat + i, 0.13)
    return {name: np.stack([s, s], 1).astype(np.float32) for name, s in stems.items()}


if __name__ == "__main__":
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "demo-song.wav")
    sf.write(target, sum(make_stems().values()), SR)
    print(f"wrote {target}")
