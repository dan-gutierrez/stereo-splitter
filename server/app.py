"""Stereo Splitter: the local web server. Routes only.

Run `python app.py`, then open http://localhost:5001
"""

import os
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

import numpy as np
import soundfile as sf
from flask import Flask, abort, jsonify, request, send_file, send_from_directory
from werkzeug.exceptions import HTTPException

from core import analysis, dsp, mix_document
from intent import engine as assistant

from .jobs import JobStore, pick_device
from .render import render_mix

ROOT = Path(__file__).resolve().parent.parent
CACHE = Path(os.environ.get("STEREO_SPLITTER_CACHE", ROOT / "cache"))
PORT = int(os.environ.get("STEREO_SPLITTER_PORT", "5001"))
ALLOWED_EXT = {".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg", ".aiff", ".aif"}
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
FFMPEG = shutil.which("ffmpeg") is not None
DEVICE = pick_device()

app = Flask(__name__, static_folder=str(ROOT / "shells" / "web"), static_url_path="/web")
jobs = JobStore(CACHE, DEVICE)


# ---------------------------------------------------------------------- helpers

@app.before_request
def only_this_computer():
    """Other websites open in the same browser must not drive this server."""
    if urlsplit(f"//{request.host}").hostname not in LOCAL_HOSTS:
        abort(403, "this server only answers on localhost")
    origin = request.headers.get("Origin")
    if origin and urlsplit(origin).netloc != request.host:
        abort(403, "requests from other sites are not allowed")


@app.errorhandler(HTTPException)
def json_error(exc):
    return jsonify(error=exc.description), exc.code


def get_job(job_id: str, ready: bool = True):
    job = jobs.get(job_id)
    if job is None:
        abort(404, "unknown job")
    if ready and job.state != "ready":
        abort(400, f"job is {job.state}, not ready")
    return job


def json_body() -> dict:
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else {}


def to_mp3(wav_path: Path) -> Path:
    mp3_path = wav_path.with_suffix(".mp3")
    if mp3_path.exists() and mp3_path.stat().st_mtime_ns > wav_path.stat().st_mtime_ns:
        return mp3_path
    part = wav_path.with_suffix(".part.mp3")
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path),
             "-codec:a", "libmp3lame", "-b:a", "320k", str(part)],
            check=True,
        )
    except subprocess.CalledProcessError:
        abort(500, "ffmpeg could not make the MP3")
    os.replace(part, mp3_path)
    return mp3_path


def write_wav(path: Path, audio: np.ndarray, sr: int) -> None:
    """Write next to the target, then swap: a player still reading the old file keeps it."""
    part = path.with_suffix(".part.wav")
    sf.write(part, audio, sr, subtype="PCM_16")
    os.replace(part, path)


def send_audio(wav_path: Path, download_name: str):
    if request.args.get("fmt") == "mp3":
        if not FFMPEG:
            abort(400, "ffmpeg not installed; mp3 unavailable")
        return send_file(to_mp3(wav_path), mimetype="audio/mpeg",
                         download_name=download_name + ".mp3")
    return send_file(wav_path, mimetype="audio/wav", download_name=download_name + ".wav")


# ----------------------------------------------------------------------- routes

@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/config")
def config():
    return jsonify(ffmpeg=FFMPEG, device=DEVICE)


@app.post("/upload")
def upload():
    f = request.files.get("file")
    if f is None or not f.filename:
        abort(400, "no file uploaded")
    ext = Path(f.filename).suffix.lower()
    if ext not in ALLOWED_EXT:
        abort(400, f"unsupported file type {ext}")
    data = f.read()
    if not data:
        abort(400, "empty file")
    job = jobs.open(data, ext, Path(f.filename).stem)
    return jsonify(job_id=job.id, state=job.state)


@app.get("/status/<job_id>")
def status(job_id: str):
    job = get_job(job_id, ready=False)
    return jsonify(state=job.state, error=job.error, progress=job.progress, stems=job.stems,
                   name=job.name, bpm=job.bpm, duration_s=job.duration_s, device=DEVICE)


@app.post("/render/<job_id>")
def render(job_id: str):
    job = get_job(job_id)
    body = json_body()
    unknown = mix_document.unknown_modes(body, job.stems)
    if unknown:
        abort(400, f"unknown mode {unknown[0]!r}, expected one of {mix_document.MODES}")
    settings = mix_document.normalize(body, job.stems)

    with job.file_lock:
        out = render_mix(job.load_stems(), job.sr, settings, bpm=job.bpm,
                         ref_rms=job.ref_rms, preview=bool(body.get("preview")))
        write_wav(job.dir / "mix.wav", out, job.sr)
        (job.dir / "mix.mp3").unlink(missing_ok=True)

    peak = float(np.max(np.abs(out))) + 1e-12
    return jsonify(url=f"/result/{job_id}", mono=analysis.mono_metrics(out),
                   duration_s=round(len(out) / job.sr, 2),
                   peak_db=round(20.0 * np.log10(peak), 2))


@app.get("/result/<job_id>")
def result(job_id: str):
    job = get_job(job_id)
    wav_path = job.dir / "mix.wav"
    if not wav_path.exists():
        abort(404, "not rendered yet")
    with job.file_lock:
        return send_audio(wav_path, f"{job.name} (stereo edit)")


@app.get("/stem/<job_id>/<name>")
def stem(job_id: str, name: str):
    job = get_job(job_id)
    with job.file_lock:
        if name == "instrumental":
            others = [s for s in job.stems if s != "vocals"]
            if not others:
                abort(404, "no instrumental stems")
            path = job.dir / "instrumental.wav"
            if not path.exists():
                write_wav(path, dsp.mix([job.load_stem(s) for s in others]), job.sr)
            return send_audio(path, f"{job.name} (instrumental)")
        if name not in job.stems:
            abort(404, f"unknown stem {name!r}")
        label = "a cappella" if name == "vocals" else name
        return send_audio(job.stems_dir / f"{name}.wav", f"{job.name} ({label})")


@app.get("/chat/health")
def chat_health():
    return jsonify(assistant.health())


@app.post("/chat/<job_id>")
def chat(job_id: str):
    job = get_job(job_id)
    body = json_body()
    try:
        return jsonify(assistant.chat(
            messages=body.get("messages"), current_settings=body.get("settings"),
            stems=job.stems, bpm=job.bpm, name=job.name))
    except assistant.OllamaError as exc:
        abort(502, str(exc))


@app.post("/cleanup/<job_id>")
def cleanup(job_id: str):
    jobs.close(job_id)
    return jsonify(ok=True)


def main():
    device = {"mps": "Apple GPU (MPS)", "cuda": "NVIDIA GPU"}.get(DEVICE, "CPU")
    print(f"\n  Stereo Splitter -> http://localhost:{PORT}"
          f"   [{device}, ffmpeg={'yes' if FFMPEG else 'no'}]\n")
    app.run(host="127.0.0.1", port=PORT, debug=False)


if __name__ == "__main__":
    main()
