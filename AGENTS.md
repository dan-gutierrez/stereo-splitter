# For coding agents

Read [CONTRIBUTING.md](CONTRIBUTING.md) for commands and rules, and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for how the parts connect. In short:

- Test with `python -m pytest -n 4`, from an environment with `requirements-dev.txt`. Say so if browser tests were skipped.
- Separation is replaced in the tests. After a change to `server/jobs.py`, `start.sh` or `requirements.txt`, also run `./venv/bin/python tools/check_separation.py`.
- `core/` knows nothing of the web, `server/app.py` holds routes only, the page holds no audio code.
- Every setting passes through `core/mix_document.py`. Its ranges must equal the schema.
- Do not commit audio, `cache/` or `venv/`. Do not push, tag or release unless asked.
