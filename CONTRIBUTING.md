# Contributing

Thank you for helping. For anything larger than a small fix, open an issue first. [docs/GOOD_FIRST_ISSUES.md](docs/GOOD_FIRST_ISSUES.md) has tasks to begin with.

## Set up

```bash
python3 -m venv .venv-dev && source .venv-dev/bin/activate    # Python 3.10 or newer
pip install -r requirements-dev.txt
playwright install chromium
```

This is separate from `venv/`, which `./start.sh` makes for the app itself, with Demucs.

## Work

```bash
./start.sh                                      # run the app
python tools/demo_song.py demo-song.wav         # a test song
python -m pytest -n 4                           # all tests
python -m pytest tests/test_dsp.py              # one file
./venv/bin/python tools/check_separation.py     # the real Demucs
```

The page has no build step: change a file in `shells/web/` and reload. After a change in Python, start the server again.

## Rules

- A fixed bug or a new behavior comes with a test.
- Settings go through the Mix Document. A new setting needs the schema, `core/mix_document.py`, `server/render.py` and the page.
- The page loads nothing from other servers.
- Test audio is synthesized. No recordings, artist names or song titles in code, tests or pictures.
- A new dependency goes into `docs/LICENSES.md`.
- Colors and sizes come from the variables at the top of `styles.css`.

## Pull requests

Keep them small, one subject each. The template lists what to check. By contributing you agree that your work is under the [MIT license](LICENSE).

How to make a release: [docs/RELEASING.md](docs/RELEASING.md).
