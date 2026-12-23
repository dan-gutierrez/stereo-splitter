"""The page in a real browser, on the real server, with separation replaced.

    playwright install chromium     once, before the first run
"""

import os
import threading
import time

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import Error, expect, sync_playwright  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from conftest import sine, stereo, wav_bytes, write_stems  # noqa: E402
from server import app as server_app  # noqa: E402
from server.jobs import Cancelled, JobStore  # noqa: E402

SONG = {"name": "demo.wav", "mimeType": "audio/wav", "buffer": wav_bytes(stereo(sine(330, 1)))}


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        try:
            chromium = p.chromium.launch()
        except Error as exc:
            if os.environ.get("CI"):
                raise
            pytest.skip(f"no browser: {exc.message.splitlines()[0]}")
        yield chromium
        chromium.close()


class Site:
    """The running server. `hold` keeps a separation going until it is cleared."""

    def __init__(self, folder):
        self.hold = False
        self.cancelled = 0
        server_app.jobs = JobStore(folder, "cpu", self.separate)
        self.server = make_server("127.0.0.1", 0, server_app.app, threaded=True)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def separate(self, job, input_path, out_dir, device):
        while self.hold:
            job.progress = 42
            if job.cancelled:
                self.cancelled += 1
                raise Cancelled
            time.sleep(0.02)
        write_stems(out_dir, 12)
        return out_dir


@pytest.fixture
def site(tmp_path, monkeypatch):
    monkeypatch.setattr(server_app, "jobs", None)
    monkeypatch.setattr(server_app.assistant, "health", lambda: {
        "available": True, "model": "test", "model_pulled": True, "error": None})
    running = Site(tmp_path)
    yield running
    running.hold = False
    running.server.shutdown()


@pytest.fixture
def page(browser, site):
    page = browser.new_page()
    page.problems = []
    page.requested = []
    page.on("pageerror", lambda e: page.problems.append(str(e)))
    page.on("request", lambda r: page.requested.append(r.url))
    page.goto(site.url)
    yield page
    page.close()
    assert page.problems == []


def open_song(page):
    page.set_input_files("#fileInput", SONG)
    expect(page.locator("#mixer")).to_be_visible(timeout=10000)


def card(page, stem):
    return page.locator("#stemList .card").filter(has=page.locator(".stem-name", has_text=stem))


def test_song_to_download(page, site):
    open_song(page)
    expect(page.locator("#trackName")).to_have_text("demo")
    expect(page.locator("#bpmBadge")).to_have_text("100 BPM")
    card(page, "Vocals").get_by_role("button", name="Left", exact=True).click()
    page.click("#renderBtn")
    expect(page.locator("#resultKind")).to_have_text("Full render", timeout=20000)
    with page.expect_download() as got:
        page.click("#dlWav")
    assert got.value.suggested_filename == "demo (stereo edit).wav"
    page.click("#stemsBtn")
    with page.expect_download() as got:
        page.get_by_role("button", name="Instrumental").click()
    assert got.value.suggested_filename == "demo (instrumental).wav"


def test_nothing_is_loaded_from_outside(page, site):
    open_song(page)
    outside = [u for u in page.requested if not u.startswith((site.url, "data:", "blob:"))]
    assert outside == []


def test_same_file_can_be_chosen_again_after_an_error(page):
    text = {"name": "notes.txt", "mimeType": "text/plain", "buffer": b"x"}
    page.set_input_files("#fileInput", text)
    expect(page.locator("#errorBanner")).to_contain_text("not a supported format")
    assert page.evaluate("document.getElementById('fileInput').value") == ""


def test_aif_is_accepted(page):
    page.set_input_files("#fileInput", {**SONG, "name": "demo.aif"})
    expect(page.locator("#mixer")).to_be_visible(timeout=10000)


def test_new_song_stops_the_separation(page, site):
    site.hold = True
    page.set_input_files("#fileInput", SONG)
    expect(page.locator("#sepPct")).to_have_text("42%", timeout=10000)
    page.click("#cancelBtn")
    expect(page.locator("#landing")).to_be_visible()
    for _ in range(100):
        if site.cancelled:
            break
        time.sleep(0.02)
    assert site.cancelled == 1


def test_leaving_during_the_upload_does_not_open_the_song_later(page):
    page.evaluate("""() => {
      const real = window.fetch;
      window.fetch = async (url, options) => {
        const answer = await real(url, options);
        if (url === "/upload") await new Promise((done) => { window.finishUpload = done; });
        return answer;
      };
    }""")
    page.set_input_files("#fileInput", SONG)
    page.wait_for_function("typeof window.finishUpload === 'function'")
    page.click("#cancelBtn")
    page.evaluate("window.finishUpload()")
    page.wait_for_timeout(500)
    expect(page.locator("#landing")).to_be_visible()


def test_server_restart_is_reported(page, site):
    site.hold = True
    page.set_input_files("#fileInput", SONG)
    expect(page.locator("#sepPct")).to_have_text("42%", timeout=10000)
    server_app.jobs = JobStore(server_app.jobs.cache_dir, "cpu", site.separate)
    expect(page.locator("#errorBanner")).to_contain_text("no longer knows this song", timeout=10000)


def test_file_dropped_beside_the_dropzone_does_not_replace_the_page(page):
    prevented = page.evaluate("""() => {
      const drop = new DragEvent("drop", { bubbles: true, cancelable: true, dataTransfer: new DataTransfer() });
      return !document.body.dispatchEvent(drop);
    }""")
    assert prevented


def test_hidden_controls_are_out_of_keyboard_reach(page):
    open_song(page)
    drums = card(page, "Drums")   # centered: only the volume row applies
    expect(drums.get_by_label("Volume")).to_be_visible()
    expect(drums.get_by_label("Pan depth")).to_be_hidden()


def test_assistant_settings_land_on_choices_the_page_has(page, monkeypatch):
    def chat(messages, current_settings, **song):
        current_settings["stems"]["vocals"].update(mode="eightd", sync_beats=12)
        current_settings["global"]["speed"] = 0.85
        return {"reply": "Orbiting.", "settings": current_settings, "action": "none"}

    monkeypatch.setattr(server_app.assistant, "chat", chat)
    open_song(page)
    page.fill("#chatInput", "orbit the vocals")
    page.press("#chatInput", "Enter")
    expect(page.locator("#speedVal")).to_have_text("85%")
    sync = card(page, "Vocals").locator('[data-sync="edSync"] [aria-pressed="true"]')
    assert sync.inner_text() in ("8", "16")


def test_phone_width_has_no_sideways_scroll(page):
    page.set_viewport_size({"width": 375, "height": 800})
    open_song(page)
    assert page.evaluate("document.documentElement.scrollWidth") == 375
