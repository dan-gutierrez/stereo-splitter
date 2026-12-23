"""Shared fixtures. Every sound here is synthesized; nothing is downloaded."""

import io
import json
import os
import sys
import tempfile
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
# Never touch the real stem cache. Must be set before the server is imported.
os.environ["STEREO_SPLITTER_CACHE"] = tempfile.mkdtemp(prefix="stereo-splitter-tests-")

from server import app as server_app  # noqa: E402
from server.jobs import Job  # noqa: E402

SR = 44100
STEM_PITCH = {"vocals": 440, "drums": 110, "bass": 55, "other": 880}


def sine(freq: float, seconds: float, level: float = 0.25) -> np.ndarray:
    t = np.arange(int(SR * seconds)) / SR
    return (np.sin(2 * np.pi * freq * t) * level).astype(np.float32)


def stereo(mono: np.ndarray) -> np.ndarray:
    return np.stack([mono, mono], axis=1)


def wav_bytes(audio: np.ndarray) -> bytes:
    buf = io.BytesIO()
    sf.write(buf, audio, SR, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def write_stems(folder: Path, seconds: float) -> None:
    """Four sine stems; the drums pulse at 100 BPM."""
    folder.mkdir(parents=True, exist_ok=True)
    for name, freq in STEM_PITCH.items():
        s = sine(freq, seconds)
        if name == "drums":
            t = np.arange(len(s)) / SR
            s = s * ((t % 0.6) < 0.05)
        sf.write(folder / f"{name}.wav", stereo(s.astype(np.float32)), SR)


@pytest.fixture
def client():
    return server_app.app.test_client()


@pytest.fixture
def ready_job(tmp_path):
    """A 10-second song that is already separated."""
    write_stems(tmp_path / "stems", 10)
    job = Job(id="readyjob", dir=tmp_path, name="demo", state="ready", progress=100,
              stems=list(STEM_PITCH), sr=SR, duration_s=10.0, ref_rms=0.3, bpm=120.0)
    server_app.jobs.add(job)
    yield job
    server_app.jobs.close(job.id)


@pytest.fixture
def schema():
    return json.loads((ROOT / "schema" / "mix_document.schema.json").read_text())
