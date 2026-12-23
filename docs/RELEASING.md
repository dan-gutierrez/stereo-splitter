# Release checklist

1. On `main`, with nothing uncommitted: CI is green.
2. On a fresh clone in a new folder: `./start.sh` sets up, starts and opens the page.
3. In that clone: `./venv/bin/python tools/check_separation.py` prints `ok`. Or start the "Real separation" workflow on GitHub.
4. By hand, with a song you own: separate, preview, full render, WAV, MP3, one stem, "New song" during a separation. In Safari and in Chrome.
5. With Ollama running: one request to the assistant moves the controls.
6. If the page changed: take new pictures with `tools/pictures.py` and look at each one. Update `design-system/project/` when a color, size or component changed.
7. If `requirements.txt` changed: update `docs/LICENSES.md`.
8. In `CHANGELOG.md`, rename "Unreleased" to the version and the date. Use `0.x.0` until the settings format is fixed.
9. Commit, then `git tag v0.x.0 && git push origin main v0.x.0`.
10. `gh release create v0.x.0 --notes-file <the changelog part>`.
