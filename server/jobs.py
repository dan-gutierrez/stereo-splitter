"""Songs being separated or ready to mix, and the stem cache on disk.

Cache layout, one folder per song, named after the hash of the file:

    cache/<job id>/meta.json          name, stems, bpm, loudness
    cache/<job id>/stems/<name>.wav   one file per stem
    cache/<job id>/mix.wav            the latest render
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import uuid
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import soundfile as sf

from core import analysis

STEM_NAMES = ["vocals", "drums", "bass", "other"]
DEMUCS_MODEL = "htdemucs"
META_KEYS = ("name", "stems", "sr", "duration_s", "ref_rms", "bpm")


class Cancelled(Exception):
    """The user moved on to another song while this one was separating."""


def pick_device() -> str:
    try:
        import torch

        if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            return "mps"
        if torch.cuda.is_available():
            return "cuda"
    except Exception:
        pass
    return "cpu"


@dataclass
class Job:
    id: str
    dir: Path
    name: str
    state: str = "separating"  # separating | ready | error
    error: str | None = None
    progress: int | None = None  # None until Demucs starts on the song itself
    stems: list = field(default_factory=list)
    sr: int = 44100
    duration_s: float | None = None
    ref_rms: float | None = None
    bpm: float | None = None
    cancelled: bool = False
    process: subprocess.Popen | None = None
    # One render or conversion at a time: they write to the same files.
    file_lock: threading.Lock = field(default_factory=threading.Lock)

    @property
    def stems_dir(self) -> Path:
        return self.dir / "stems"

    def load_stem(self, name: str) -> np.ndarray:
        audio, _ = sf.read(self.stems_dir / f"{name}.wav", dtype="float32", always_2d=True)
        return audio

    def load_stems(self) -> dict:
        return {name: self.load_stem(name) for name in self.stems}


def run_demucs(job: Job, input_path: Path, out_dir: Path, device: str) -> Path:
    """Separate `input_path`; returns the folder that holds the stem files.

    Tries `device` first and falls back to the CPU when that fails.
    """
    env = {**os.environ, "PYTORCH_ENABLE_MPS_FALLBACK": "1", "PYTHONUNBUFFERED": "1"}
    output = b""
    for dev in dict.fromkeys([device, "cpu"]):
        shutil.rmtree(out_dir, ignore_errors=True)
        job.progress = None
        if job.cancelled:
            raise Cancelled
        proc = subprocess.Popen(
            [sys.executable, "-m", "demucs", "-n", DEMUCS_MODEL, "-d", dev,
             "--out", str(out_dir), str(input_path)],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
        )
        job.process = proc
        if job.cancelled:  # cancelled between the check above and the start
            proc.kill()
        output, on_song = b"", False
        while chunk := proc.stdout.read1(4096):
            output = (output + chunk)[-4000:]
            # The first run also prints a progress bar for the model download.
            on_song = on_song or b"Separating track" in output
            percents = re.findall(rb"(\d{1,3})%", output.rpartition(b"Separating track")[2])
            if on_song and percents:
                job.progress = min(99, int(percents[-1]))
        code = proc.wait()
        job.process = None
        if job.cancelled:
            raise Cancelled
        if code == 0:
            folders = [p for p in (out_dir / DEMUCS_MODEL).iterdir() if p.is_dir()]
            if not folders:
                raise RuntimeError("demucs produced no output")
            return folders[0]
    raise RuntimeError("demucs failed:\n" + output.decode(errors="ignore")[-1500:])


class JobStore:
    def __init__(self, cache_dir: Path, device: str, separate=run_demucs):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.device = device
        self.separate = separate
        self._jobs: dict = {}
        self._lock = threading.Lock()

    def get(self, job_id: str) -> Job | None:
        return self._jobs.get(job_id)

    def add(self, job: Job) -> Job:
        self._jobs[job.id] = job
        return job

    def open(self, data: bytes, ext: str, name: str) -> Job:
        """The job for this file: running, restored from the cache, or new."""
        job_id = hashlib.sha256(data).hexdigest()[:16]
        with self._lock:
            job = self._jobs.get(job_id)
            if job and job.state != "error":
                job.name = name
                return job
            job = self._restore(job_id, name)
            if job:
                return self.add(job)
            job = self.add(Job(id=job_id, dir=self.cache_dir / job_id, name=name))
            threading.Thread(target=self._run, args=(job, data, ext), daemon=True).start()
            return job

    def close(self, job_id: str) -> None:
        """Forget a job. Finished stems stay cached; a running separation stops."""
        with self._lock:
            job = self._jobs.pop(job_id, None)
        if job and job.state == "separating":
            job.cancelled = True
            if job.process:
                job.process.kill()

    def _restore(self, job_id: str, name: str) -> Job | None:
        folder = self.cache_dir / job_id
        try:
            meta = json.loads((folder / "meta.json").read_text())
            job = Job(id=job_id, dir=folder, state="ready", progress=100,
                      **{key: meta[key] for key in META_KEYS})
        except (OSError, ValueError, KeyError, TypeError):
            return None
        job.name = name
        if not job.stems or not all((job.stems_dir / f"{s}.wav").exists() for s in job.stems):
            return None
        return job

    def _run(self, job: Job, data: bytes, ext: str) -> None:
        # Each run gets its own work folder, so a cancelled run that is still
        # shutting down cannot touch the files of the next one.
        work = job.dir / f"work-{uuid.uuid4().hex[:8]}"
        try:
            work.mkdir(parents=True)
            input_path = work / f"input{ext}"
            input_path.write_bytes(data)
            produced = self.separate(job, input_path, work / "sep", self.device)
            job.stems_dir.mkdir(exist_ok=True)
            for name in STEM_NAMES:
                if (produced / f"{name}.wav").exists():
                    os.replace(produced / f"{name}.wav", job.stems_dir / f"{name}.wav")
                    job.stems.append(name)
            if not job.stems:
                raise RuntimeError("no stem files found in demucs output")
            _analyze(job)
            meta = {key: getattr(job, key) for key in META_KEYS}
            (job.dir / "meta.json").write_text(json.dumps(meta))
            job.progress = 100
            job.state = "ready"
        except Cancelled:
            pass
        except Exception as exc:
            job.error = str(exc)
            job.state = "error"
        finally:
            shutil.rmtree(work, ignore_errors=True)
            try:
                job.dir.rmdir()  # only succeeds when nothing was cached
            except OSError:
                pass


def _analyze(job: Job) -> None:
    """Duration, loudness of the original, and tempo."""
    stems = {}
    for name in job.stems:
        stems[name], job.sr = sf.read(
            job.stems_dir / f"{name}.wav", dtype="float32", always_2d=True)
    original = sum_stems(stems)
    job.duration_s = round(len(original) / job.sr, 2)
    job.ref_rms = analysis.rms(original)

    beat = stems.get("drums")
    if beat is None or analysis.rms(beat) < 1e-4:
        beat = original
    try:
        job.bpm = analysis.estimate_bpm(beat, job.sr)
    except Exception:
        job.bpm = None  # tempo sync is optional; never fail a song over it


def sum_stems(stems: dict) -> np.ndarray:
    """The original song, rebuilt by adding its stems."""
    out = np.zeros((max(len(a) for a in stems.values()), 2), dtype=np.float32)
    for audio in stems.values():
        out[: len(audio)] += audio
    return out
