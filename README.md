# Stereo Splitter

Put any song anywhere in the room. Stereo Splitter takes a song apart into vocals, drums, bass and everything else, and lets you place each part in the stereo space. It is for people who make headphone edits and want to do it on their own computer.

![The page at work: a song is dropped in and separated, the vocals start to orbit, the song is slowed down and rendered](docs/images/demo.gif)

*Recorded from the running app. The song is synthesized by `tools/demo_song.py`; waiting time is shortened.*

## Start

You need Python 3.10 to 3.14 on a Mac or Linux. [ffmpeg](https://ffmpeg.org) is optional; it adds MP3 downloads and more input formats.

```bash
git clone https://github.com/danguez4065-oss/stereo-splitter.git
cd stereo-splitter
./start.sh
```

The first run downloads PyTorch and Demucs into `venv/`, then opens http://localhost:5001. Later runs start right away. On a Mac you can also double-click `Start Stereo Splitter.command`.

The first song also downloads the separation model (84 MB), once. A 35-second song then took about 4 seconds on an M5 Pro GPU and 6 seconds on its CPU.

## What it does

### Place each part

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/mixer-dark.png">
  <img src="docs/images/mixer-light.png" alt="The mixer: vocals on 8D, one orbit every 16 beats, and drums on the left">
</picture>

| Mode | What you hear |
|---|---|
| Center | The part as it was mixed |
| Wide | The same sound in both ears, one side 5 to 35 ms late, so it wraps around your head |
| Left, Right | One speaker only |
| Auto-pan | Sweeps between the speakers |
| 8D | Circles around you, darker and quieter when it is behind you |

Auto-pan and 8D can follow the tempo of the song, which is measured for you.

### Change the whole song

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/effects-dark.png">
  <img src="docs/images/effects-light.png" alt="Master effects: slowed to 88 percent, reverb at 35 percent, match loudness on">
</picture>

Slow it down or speed it up (65% to 120%, the pitch moves too), add reverb, and keep it as loud as the original.

### Listen and download

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/result-dark.png">
  <img src="docs/images/result-light.png" alt="The result: a player, a mono check, and downloads for WAV, MP3 and stems">
</picture>

Preview the loudest 20 seconds or render the full song. A check warns you when the edit would lose sound on a single speaker. Download the result, the a cappella, the instrumental or any single part as WAV or MP3.

### Ask for it in words (optional)

With [Ollama](https://ollama.com) running and a model pulled, you can type "wrap the vocals around my head and slow it down a little" and the assistant moves the controls.

```bash
ollama pull gemma4:12b                       # 7.6 GB, once
STEREO_SPLITTER_MODEL=<other model> ./start.sh   # to use another one
```

## Your music stays with you

The server only answers on your own computer, and the page loads nothing from outside. The internet is used for the setup and the model download. After that, Demucs may still contact Hugging Face to check for a newer model; your music is never sent.

Separated songs are kept in `cache/`, so the same song opens at once next time. You can delete that folder.

An edit is still a version of the original recording. You need the rights to publish it.

## Where things are

| Path | What |
|---|---|
| `start.sh` | Setup and start |
| `core/` | The sound: panning, effects, tempo and mono checks, and the rules for settings |
| `server/` | Web server: `app.py` routes, `jobs.py` separation and cache, `render.py` stems to song |
| `intent/engine.py` | The assistant: prompt, call to Ollama, check of the answer |
| `shells/web/` | The page: `index.html`, `styles.css`, `js/`. No build step |
| `schema/` | The Mix Document, the settings format every part uses |
| `tests/`, `tools/` | Tests; the demo song, the pictures and the real separation check |
| `design-system/project/` | Colors, type and components of the page |

To change a sound, start in `core/dsp.py` or `core/effects.py`. To change a control, start in `shells/web/js/mixer.js`. [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) shows how they connect.

## Test

```bash
python3 -m venv .venv-dev && source .venv-dev/bin/activate
pip install -r requirements-dev.txt
playwright install chromium
python -m pytest -n 4
```

The tests need neither Demucs nor Ollama. `./venv/bin/python tools/check_separation.py` tests the real separation.

## State

A working prototype, no numbered release yet. Tried on macOS with Apple silicon; Linux is covered by the automatic tests but not by a real separation. Windows has no start script. [docs/ROADMAP.md](docs/ROADMAP.md) has the plans and [docs/GOOD_FIRST_ISSUES.md](docs/GOOD_FIRST_ISSUES.md) has small tasks to begin with. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

The code is [MIT](LICENSE). **The separation model is a separate matter:** its authors say the license of the weights is not clear, because part of the training music was only usable for research. Read [docs/LICENSES.md](docs/LICENSES.md) before any commercial use.
