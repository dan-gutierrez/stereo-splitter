"""Take the README pictures and the animation from the running app.

    ./start.sh                                   in one window
    python tools/demo_song.py /tmp/demo-song.wav
    python tools/pictures.py /tmp/demo-song.wav  in another; needs Playwright and ffmpeg

Only the synthesized demo song may appear in pictures. For the progress screen
the song must not be in cache/ yet.
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = f"http://localhost:{os.environ.get('STEREO_SPLITTER_PORT', '5001')}"
OUT = Path(__file__).resolve().parents[1] / "docs" / "images"
SONG = sys.argv[1]
WAIT = 120_000


def open_song(page):
    page.set_input_files("#fileInput", SONG)
    page.wait_for_selector("#mixer:not([hidden])", timeout=WAIT)


def card(page, index):
    return page.locator("#stemList .card").nth(index)


def orbit(page, index):
    card(page, index).get_by_role("button", name="8D").click()
    card(page, index).locator("[data-sync=edSync] button", has_text="16").click()


def animation(browser, folder):
    page = browser.new_page(viewport={"width": 900, "height": 500}, color_scheme="dark")
    frames = []

    def snap(seconds, count=1):
        for _ in range(count):
            path = Path(folder) / f"{len(frames):03}.png"
            page.screenshot(path=path)
            frames.append((path, seconds))
            page.wait_for_timeout(120)

    page.goto(URL)
    page.wait_for_timeout(500)
    snap(0.14, 10)
    page.set_input_files("#fileInput", SONG)
    seen = None
    for _ in range(400):
        if page.locator("#mixer").is_visible():
            break
        text = page.locator("#sepPct").inner_text()
        if text != seen:
            page.wait_for_timeout(550)  # let the bar finish moving
            snap(0.9)
            seen = text
        page.wait_for_timeout(50)
    page.wait_for_timeout(3000)  # until a "Loaded from cache" note is gone
    snap(1.4)
    vocals = card(page, 0)
    for mode in ("Left", "Auto-pan", "8D"):
        vocals.get_by_role("button", name=mode).click()
        snap(0.08, 3)
        page.wait_for_timeout(300)
        snap(0.8)
    vocals.locator("[data-sync=edSync] button", has_text="8").click()
    page.wait_for_timeout(300)
    snap(1.0)
    page.locator("#masterCard").evaluate("el => scrollTo(0, el.offsetTop + el.offsetHeight + 12 - innerHeight)")
    for speed, reverb in (("1", "0"), ("0.96", "12"), ("0.92", "24"), ("0.88", "35")):
        page.locator("#speedSl").fill(speed)
        page.locator("#reverbSl").fill(reverb)
        snap(0.25)
    snap(0.8)
    page.evaluate("scrollTo(0, document.body.scrollHeight)")
    page.click("#renderBtn")
    snap(0.6)
    page.wait_for_selector("#resultCard:not([hidden])", timeout=WAIT)
    page.evaluate("scrollTo(0, document.body.scrollHeight)")
    page.wait_for_timeout(1200)
    snap(2.6)

    listing = Path(folder) / "frames.txt"
    lines = [f"file '{path}'\nduration {seconds}" for path, seconds in frames]
    listing.write_text("\n".join(lines) + f"\nfile '{frames[-1][0]}'\n")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
         "-vf", "split[a][b];[a]palettegen=max_colors=64:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle",
         "-fps_mode", "vfr", str(OUT / "demo.gif")], check=True)


def stills(browser):
    for scheme in ("dark", "light"):
        page = browser.new_page(viewport={"width": 1000, "height": 700}, device_scale_factor=2,
                                color_scheme=scheme)
        page.goto(URL)
        open_song(page)
        page.wait_for_timeout(3000)
        orbit(page, 0)
        card(page, 1).get_by_role("button", name="Left").click()
        page.wait_for_timeout(500)
        page.screenshot(path=OUT / f"mixer-{scheme}.png")
        page.locator("#speedSl").fill("0.88")
        page.locator("#reverbSl").fill("35")
        page.click("#renderBtn")
        page.wait_for_selector("#resultCard:not([hidden])", timeout=WAIT)
        page.wait_for_timeout(1200)
        # The header sticks to the top and would lie over the cards.
        page.add_style_tag(content="header { position: static !important }")
        page.locator("#masterCard").screenshot(path=OUT / f"effects-{scheme}.png")
        page.locator("#resultCard").screenshot(path=OUT / f"result-{scheme}.png")
        page.close()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p, tempfile.TemporaryDirectory() as folder:
        chromium = p.chromium.launch()
        animation(chromium, folder)
        stills(chromium)
        chromium.close()
