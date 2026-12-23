# Licenses

Checked on 2026-12-23 against the packages that `./start.sh` installed on macOS with Python 3.12, and against the pages linked here. This is a summary, not legal advice.

## In this repository

| What | License |
|---|---|
| The code and documents | [MIT](../LICENSE) |
| Space Grotesk, `shells/web/fonts/SpaceGrotesk.woff2` (and its copy in `design-system/`) | SIL Open Font License 1.1, [text](../shells/web/fonts/OFL.txt) |

## The separation model: read this one

The app uses the pretrained model `htdemucs`. It is not in this repository; Demucs downloads it from [Hugging Face](https://huggingface.co/adefossez/HTDemucs) on first use.

- The Demucs **code** is MIT.
- The **weights** have no clear license. The [Demucs README](https://github.com/adefossez/demucs#license) says: "The license of the weights is not clear: MusDB contains some data that were only usable for research purpose." The model page on Hugging Face names no license.

The MIT license of Stereo Splitter does not cover the model. If you want to use it commercially, settle that question first or use another model.

## Installed by `requirements.txt`

| Package | License |
|---|---|
| Flask, Werkzeug, Jinja2, click, itsdangerous, MarkupSafe | BSD |
| blinker | MIT |
| NumPy | BSD-3-Clause and other permissive licenses |
| SciPy | BSD |
| soundfile | BSD-3-Clause. Its package contains libsndfile, which is LGPL |
| Demucs, einops, julius, PyYAML | MIT |
| PyTorch | BSD-3-Clause, Apache-2.0 and other permissive licenses |
| lameenc | LGPL-3.0-or-later |
| sphn, safetensors, huggingface-hub, hf-xet | Apache-2.0 |
| tqdm | MPL-2.0 and MIT |

The other packages that these bring along are MIT, MIT-0, BSD, Apache-2.0 or PSF-2.0. The LGPL and MPL packages are installed unchanged by pip and not copied into this repository. Anyone who ships an app bundle with them inside must meet their terms.

To list them yourself: `pip install pip-licenses && pip-licenses` in the `venv`.

## Used when present, never installed by us

| Program | License |
|---|---|
| ffmpeg | LGPL or GPL, depending on the build |
| Ollama | MIT |
| gemma4:12b, the default assistant model | Apache-2.0, as shown on its [Ollama page](https://ollama.com/library/gemma4:12b) |

## For development only

pytest and pytest-xdist (MIT), jsonschema (MIT), Playwright (Apache-2.0).
