import hashlib
import io
import json
import threading
import time

import jsonschema
import numpy as np
import pytest
import soundfile as sf

from conftest import SR, STEM_PITCH, sine, stereo, wav_bytes, write_stems
from core import analysis
from server import app as server_app
from server.jobs import Cancelled, JobStore, run_demucs

needs_ffmpeg = pytest.mark.skipif(not server_app.FFMPEG, reason="ffmpeg is not installed")

SETTINGS = {
    "stems": {
        "vocals": {"mode": "wide", "haas_ms": 20, "gain_db": 0},
        "drums": {"mode": "center"},
        "bass": {"mode": "center"},
        "other": {"mode": "eightd", "rate_hz": 0.125, "depth": 0.9, "sync_beats": 16, "gain_db": -2},
    },
    "global": {"speed": 0.85, "reverb": 0.4, "loudness_match": True},
}


def upload(client, data, name="demo.wav"):
    return client.post("/upload", data={"file": (io.BytesIO(data), name)},
                       content_type="multipart/form-data")


@pytest.fixture
def cached_song(client):
    """A 25-second song whose stems are on disk from an earlier session."""
    data = wav_bytes(stereo(sine(330, 25, 0.3)))
    job_id = hashlib.sha256(data).hexdigest()[:16]
    folder = server_app.CACHE / job_id
    write_stems(folder / "stems", 25)
    (folder / "meta.json").write_text(json.dumps(
        {"name": "old name", "stems": list(STEM_PITCH), "sr": SR,
         "duration_s": 25.0, "ref_rms": 0.35, "bpm": 100.0}))
    yield data, job_id
    client.post(f"/cleanup/{job_id}")


def test_config(client):
    body = client.get("/config").get_json()
    assert isinstance(body["ffmpeg"], bool) and body["device"] in ("mps", "cuda", "cpu")


def test_page_and_its_files_are_served(client):
    page = client.get("/")
    assert page.status_code == 200 and b"Stereo Splitter" in page.data
    for path in ("styles.css", "js/main.js", "fonts/SpaceGrotesk.woff2", "icon.svg"):
        assert client.get(f"/web/{path}").status_code == 200, path


# ------------------------------------------------------------------ separation

def test_cached_song_opens_without_separating(client, cached_song):
    data, job_id = cached_song
    assert upload(client, data, "new name.wav").get_json() == {"job_id": job_id, "state": "ready"}
    status = client.get(f"/status/{job_id}").get_json()
    assert status["bpm"] == 100.0 and set(status["stems"]) == set(STEM_PITCH)
    assert status["name"] == "new name"


def test_cleanup_forgets_the_job_but_keeps_the_stems(client, cached_song):
    data, job_id = cached_song
    upload(client, data)
    client.post(f"/cleanup/{job_id}")
    assert client.get(f"/status/{job_id}").status_code == 404
    assert upload(client, data).get_json()["state"] == "ready"


def wait_for(job, state):
    for _ in range(200):
        if job.state == state:
            return
        time.sleep(0.02)
    raise AssertionError(f"job is {job.state} ({job.error}), expected {state}")


def test_new_song_is_separated_measured_and_cached(tmp_path):
    def separate(job, input_path, out_dir, device):
        assert input_path.read_bytes() == b"song"
        write_stems(out_dir, 12)
        return out_dir

    store = JobStore(tmp_path, "cpu", separate)
    job = store.open(b"song", ".wav", "demo")
    wait_for(job, "ready")
    assert job.stems == ["vocals", "drums", "bass", "other"]
    assert job.duration_s == 12.0 and abs(job.bpm - 100) < 0.5
    assert sorted(p.name for p in job.dir.iterdir()) == ["meta.json", "stems"], "work files left behind"
    assert JobStore(tmp_path, "cpu", None).open(b"song", ".wav", "demo").state == "ready"


def test_failed_separation_can_be_retried(tmp_path):
    def broken(job, *args):
        raise RuntimeError("no luck")

    store = JobStore(tmp_path, "cpu", broken)
    job = store.open(b"song", ".wav", "demo")
    wait_for(job, "error")
    assert job.error == "no luck"
    assert store.open(b"song", ".wav", "demo") is not job


FAKE_DEMUCS = """
import sys, time
print("model.safetensors: 100%", flush=True)
time.sleep(0.3)
print("Separating track x", flush=True)
print(" 42%|####      |", file=sys.stderr, flush=True)
time.sleep(60)
"""


def test_cancel_stops_demucs_and_leaves_no_files(tmp_path, monkeypatch):
    package = tmp_path / "fake"
    package.mkdir()
    (package / "demucs.py").write_text(FAKE_DEMUCS)
    monkeypatch.setenv("PYTHONPATH", str(package))
    ended = threading.Event()

    def separate(job, *args):
        try:
            return run_demucs(job, *args)
        except Cancelled:
            ended.set()
            raise

    store = JobStore(tmp_path / "cache", "cpu", separate)
    job = store.open(b"song", ".wav", "demo")
    seen = set()
    for _ in range(300):
        seen.add(job.progress)
        if job.progress == 42:
            break
        time.sleep(0.02)
    assert seen <= {None, 42}, f"the model download was shown as song progress: {seen}"
    assert job.progress == 42
    store.close(job.id)
    assert ended.wait(5), "demucs kept running after New song"
    for _ in range(100):
        if not job.dir.exists():
            break
        time.sleep(0.02)
    assert not job.dir.exists() and store.get(job.id) is None


# ------------------------------------------------------------------- rendering

def test_settings_used_here_follow_the_schema(schema):
    jsonschema.validate({"version": 1, **SETTINGS}, schema)


def test_full_render_and_preview(client, cached_song):
    data, job_id = cached_song
    upload(client, data)
    full = client.post(f"/render/{job_id}", json=SETTINGS).get_json()
    assert "correlation" in full["mono"] and full["peak_db"] <= 0
    assert full["duration_s"] > 28, "slowed was not applied"
    preview = client.post(f"/render/{job_id}", json={**SETTINGS, "preview": True}).get_json()
    assert preview["duration_s"] < full["duration_s"] - 4
    assert client.get(full["url"]).data[:4] == b"RIFF"


def test_preview_is_as_loud_as_the_same_part_of_the_song(client, tmp_path, ready_job):
    """A quiet song with one loud part: the preview plays the loud part, loud."""
    quiet = np.concatenate([sine(440, 40, 0.02), sine(440, 20, 0.4)])
    for name in ready_job.stems:
        audio = quiet if name == "vocals" else np.zeros_like(quiet)
        sf.write(ready_job.stems_dir / f"{name}.wav", stereo(audio), SR)
    ready_job.ref_rms = analysis.rms(quiet)
    client.post(f"/render/{ready_job.id}", json={"preview": True})
    out, _ = sf.read(ready_job.dir / "mix.wav")
    assert abs(analysis.rms(out) / analysis.rms(quiet[-SR * 20 :]) - 1) < 0.05


@needs_ffmpeg
def test_mp3_follows_the_latest_render(client, ready_job):
    url = f"/result/{ready_job.id}?fmt=mp3"
    client.post(f"/render/{ready_job.id}", json={})
    first = client.get(url)
    assert first.mimetype == "audio/mpeg" and len(first.data) > 10000
    assert client.get(url).data == first.data
    client.post(f"/render/{ready_job.id}", json={"stems": {"vocals": {"mode": "hard_left"}}})
    assert client.get(url).data != first.data


def test_stem_downloads(client, ready_job):
    for name in ("vocals", "drums", "instrumental"):
        answer = client.get(f"/stem/{ready_job.id}/{name}")
        assert answer.status_code == 200 and answer.data[:4] == b"RIFF", name
    assert client.get(f"/stem/{ready_job.id}/nonsense").status_code == 404


# ------------------------------------------------------------------ bad requests

def test_bad_requests(client, ready_job):
    assert client.post("/upload", data={}).status_code == 400
    assert upload(client, b"text", "notes.txt").status_code == 400
    assert upload(client, b"", "empty.wav").status_code == 400
    assert client.get("/status/nope").get_json() == {"error": "unknown job"}
    answer = client.post(f"/render/{ready_job.id}", json={"stems": {"vocals": {"mode": "bogus"}}})
    assert answer.status_code == 400 and "bogus" in answer.get_json()["error"]


@pytest.mark.parametrize("body", [
    [], "x", {"stems": []}, {"global": {"speed": "fast"}},
    {"stems": {"vocals": {"mode": "wide", "haas_ms": None, "gain_db": "loud"}}},
])
def test_unusable_settings_fall_back_to_defaults(client, ready_job, body):
    assert client.post(f"/render/{ready_job.id}", json=body).status_code == 200


def test_other_sites_cannot_use_the_server(client, ready_job):
    url = f"/cleanup/{ready_job.id}"
    assert client.post(url, headers={"Origin": "https://example.com"}).status_code == 403
    assert client.get("/config", headers={"Host": "example.com"}).status_code == 403
    assert client.post(url, headers={"Origin": "http://localhost"}).status_code == 200
