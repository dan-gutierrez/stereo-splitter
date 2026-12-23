"""The assistant, against a stand-in for Ollama on a free port."""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from conftest import STEM_PITCH
from intent import engine


def stem(**changes):
    return {"mode": "center", "gain_db": 0, "haas_ms": 18, "rate_hz": 0.25, "depth": 1,
            "sync_beats": None, **changes}


CURRENT = {"stems": {s: stem() for s in STEM_PITCH},
           "global": {"speed": 1.0, "reverb": 0.0, "loudness_match": True}}
ANSWER = {
    "reply": "Vocals now orbit your head; slowed to 85% with a dreamy hall.",
    "changed": True,
    "settings": {
        "stems": {
            "vocals": stem(mode="eightd", gain_db=99, rate_hz=9.0, depth=1.4, sync_beats=16),
            "drums": stem(), "bass": stem(mode="bogusmode"), "other": stem(gain_db=-3),
        },
        "global": {"speed": 0.85, "reverb": 0.4, "loudness_match": True},
    },
    "action": "preview",
}


class FakeOllama(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, body):
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._send({"models": [{"name": m} for m in self.server.models]})

    def do_POST(self):
        self.server.request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        time.sleep(self.server.delay)
        self._send({"message": {"role": "assistant", "content": self.server.content}})


@pytest.fixture
def ollama(monkeypatch):
    server = ThreadingHTTPServer(("127.0.0.1", 0), FakeOllama)
    server.models, server.content, server.delay = ["gemma4:12b"], json.dumps(ANSWER), 0
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(engine, "OLLAMA_URL", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setattr(engine, "MODEL", "gemma4:12b")
    yield server
    server.shutdown()
    server.server_close()


def ask(client, job, text="make the vocals spin around my head and slow it down"):
    return client.post(f"/chat/{job.id}", json={
        "messages": [{"role": "user", "content": text}], "settings": CURRENT})


def test_health(client, ollama):
    assert client.get("/chat/health").get_json() == {
        "available": True, "model": "gemma4:12b", "model_pulled": True, "error": None}


def test_health_does_not_accept_another_size_of_the_model(ollama):
    ollama.models = ["gemma4:4b"]
    assert engine.health()["model_pulled"] is False


def test_model_without_a_tag_means_latest(ollama, monkeypatch):
    monkeypatch.setattr(engine, "MODEL", "gemma4")
    ollama.models = ["gemma4:latest"]
    assert engine.health()["model_pulled"] is True


def test_answer_is_clamped(client, ollama, ready_job):
    body = ask(client, ready_job).get_json()
    vocals = body["settings"]["stems"]["vocals"]
    assert (vocals["mode"], vocals["gain_db"], vocals["rate_hz"], vocals["depth"]) == ("eightd", 6, 4, 1)
    assert body["settings"]["stems"]["bass"]["mode"] == "center", "bogus mode not replaced"
    assert body["settings"]["global"]["speed"] == 0.85 and body["action"] == "preview"
    assert "orbit" in body["reply"]


def test_answer_can_be_rendered(client, ollama, ready_job):
    settings = ask(client, ready_job).get_json()["settings"]
    assert client.post(f"/render/{ready_job.id}", json={**settings, "preview": True}).status_code == 200


def test_request_carries_the_song_and_the_schema(client, ollama, ready_job):
    ask(client, ready_job)
    sent = ollama.request
    assert sent["model"] == "gemma4:12b" and sent["stream"] is False
    assert sent["messages"][0]["role"] == "system"
    assert "CURRENT SETTINGS" in sent["messages"][0]["content"]
    assert "BPM: 120.0" in sent["messages"][0]["content"]
    assert sent["format"]["properties"]["settings"]["properties"]["stems"]["required"] == list(STEM_PITCH)


@pytest.mark.parametrize("content", ["not json", "[]", "null"])
def test_unusable_answer_is_a_clear_error(client, ollama, ready_job, content):
    ollama.content = content
    answer = ask(client, ready_job)
    assert answer.status_code == 502 and "invalid JSON" in answer.get_json()["error"]


def test_slow_model_is_a_clear_error(client, ollama, ready_job, monkeypatch):
    monkeypatch.setattr(engine, "TIMEOUT_S", 0.2)
    ollama.delay = 1
    answer = ask(client, ready_job)
    assert answer.status_code == 502 and "did not answer" in answer.get_json()["error"]


def test_ollama_not_running(client, ready_job, monkeypatch):
    monkeypatch.setattr(engine, "OLLAMA_URL", "http://127.0.0.1:9")
    assert engine.health()["available"] is False
    answer = ask(client, ready_job)
    assert answer.status_code == 502 and "Ollama" in answer.get_json()["error"]


def test_unusable_messages(client, ready_job):
    assert client.post("/chat/nope", json={}).status_code == 404
    assert client.post(f"/chat/{ready_job.id}", json={"messages": "hi"}).status_code == 502
