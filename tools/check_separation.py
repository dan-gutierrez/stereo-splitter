"""Separate the demo song with the real Demucs and check every stem.

    ./venv/bin/python tools/check_separation.py

The tests replace Demucs, so run this before a release. The first run
downloads the model (84 MB).
"""

import io
import sys
import tempfile
import time
from pathlib import Path

import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import mix_document  # noqa: E402
from server.jobs import JobStore, pick_device  # noqa: E402
from server.render import render_mix  # noqa: E402
from tools.demo_song import BPM, SR, make_stems  # noqa: E402

buffer = io.BytesIO()
song = sum(make_stems().values())
sf.write(buffer, song, SR, format="WAV")

with tempfile.TemporaryDirectory() as folder:
    started = time.monotonic()
    job = JobStore(Path(folder), pick_device()).open(buffer.getvalue(), ".wav", "demo")
    while job.state == "separating":
        time.sleep(0.2)
    assert job.state == "ready", job.error
    assert job.stems == ["vocals", "drums", "bass", "other"], job.stems
    assert abs(job.duration_s - len(song) / SR) < 0.1, job.duration_s
    assert job.bpm and abs(job.bpm - BPM) < 0.5, job.bpm
    settings = mix_document.normalize({"stems": {"vocals": {"mode": "wide"}}}, job.stems)
    mix = render_mix(job.load_stems(), job.sr, settings, job.bpm, job.ref_rms)
    assert len(mix) and abs(mix).max() <= 1.0
    print(f"ok: {job.duration_s:.0f} s of audio separated in {time.monotonic() - started:.0f} s, {job.bpm} BPM")
