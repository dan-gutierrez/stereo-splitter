# Architecture

One Python process serves one page to one person. There is no database and no build step.

```mermaid
flowchart LR
  subgraph Browser
    Page[Page<br>shells/web]
  end
  subgraph Server[Local server]
    Routes[Routes<br>server/app.py]
    Jobs[Jobs and cache<br>server/jobs.py]
    Render[Render<br>server/render.py]
    Assistant[Assistant<br>intent/engine.py]
    Rules[Mix Document rules<br>core/mix_document.py]
    Sound[Sound<br>core/dsp, effects, analysis]
  end
  Page -- song --> Routes
  Page -- Mix Document --> Routes
  Routes --> Jobs
  Routes --> Rules
  Routes --> Render --> Sound
  Routes --> Assistant --> Rules
  Jobs -- separate process --> Demucs
  Jobs --> Cache[(cache/)]
  Assistant -- HTTP --> Ollama
```

## The Mix Document

All settings travel in one JSON object: a placement for each stem and the master effects. The page sends it, the assistant returns it, the renderer plays it. `schema/mix_document.schema.json` defines it. `core/mix_document.py` holds the same ranges and turns any input into a complete, valid document, so neither a wrong request nor a model that makes things up can reach the audio code. `tests/test_mix_document.py` fails when schema, Python and page disagree.

## A song, step by step

1. `POST /upload`: the job id is the SHA-256 of the file, shortened. A known song comes from `cache/` at once.
2. `server/jobs.py` runs Demucs in its own process, on the GPU first and on the CPU if that fails. The page asks `GET /status/<id>` every 2.5 seconds. "New song" calls `POST /cleanup/<id>`, which stops Demucs.
3. The stems are saved, and the tempo and the original loudness are measured.
4. `POST /render/<id>`: each stem is placed, then they are added up, then speed, reverb, loudness and limiter follow, in that order.
5. `GET /result/<id>` and `GET /stem/<id>/<name>` send WAV, or MP3 through ffmpeg.

## The page

| File in `shells/web/js/` | Job |
|---|---|
| `main.js` | Screens, upload, waiting |
| `mixer.js` | Stem cards and master effects; controls to Mix Document and back |
| `result.js` | Render, result card, downloads |
| `assistant.js` | Chat panel |
| `state.js` | The current song. `session` goes up with each new song, so late answers are dropped |
| `ui.js`, `format.js`, `constants.js` | Helpers, number formats, fixed choices |

## Safety

The server listens on 127.0.0.1 only. It refuses requests with another host name and requests that come from other websites, because any page open in the same browser could otherwise reach it.

## Settings from the environment

| Variable | Default |
|---|---|
| `STEREO_SPLITTER_PORT` | `5001` |
| `STEREO_SPLITTER_CACHE` | `cache/` in this folder |
| `STEREO_SPLITTER_MODEL` | `gemma4:12b` |
| `OLLAMA_URL` | `http://localhost:11434` |
| `PYTHON` | the Python that `start.sh` uses for the setup |

## Known limits

- A render loads the whole song into memory. Very long files need a lot of it.
- Jobs live in memory. After a restart, drop the song in again; it opens from the cache.
- The cache has no size limit. Delete `cache/` to empty it.
- A preview starts its sweeps at zero, so an orbit can be at another point than in the full render.
