#!/usr/bin/env bash
# Set up on the first run, then start Stereo Splitter and open it in the browser.
#   ./start.sh               set up if needed, start, open the browser
#   ./start.sh --setup-only  set up and stop
# PYTHON=/path/to/python3 chooses the Python. STEREO_SPLITTER_PORT chooses the port.
set -euo pipefail
cd "$(dirname "$0")"
port="${STEREO_SPLITTER_PORT:-5001}"
url="http://localhost:$port"

usable() { "$1" -c 'import sys; sys.exit(not (3, 10) <= sys.version_info[:2] <= (3, 14))' 2>/dev/null; }

find_python() {
  local candidate
  for candidate in ${PYTHON:+"$PYTHON"} python3.13 python3.12 python3.11 python3.10 python3.14 python3; do
    if command -v "$candidate" >/dev/null && usable "$candidate"; then echo "$candidate"; return; fi
  done
  return 1
}

# The stamp is written last, so a download that broke off is tried again.
stamp=venv/.installed
if ! cmp -s requirements.txt "$stamp"; then
  if ! python="$(find_python)"; then
    echo "Python 3.10 to 3.14 is needed. On a Mac: brew install python@3.13"
    echo "Everywhere else: https://www.python.org/downloads/"
    exit 1
  fi
  echo "Setting up with $("$python" --version). This downloads PyTorch and takes a few minutes, once."
  "$python" -m venv --clear venv
  ./venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements.txt || {
    echo "The setup did not finish; the reason is above. Fix it and run this again."
    exit 1
  }
  cp requirements.txt "$stamp"
fi

command -v ffmpeg >/dev/null || {
  echo "Note: ffmpeg is missing. MP3 downloads are off, and some file types will not open."
  echo "      Mac: brew install ffmpeg    Debian or Ubuntu: sudo apt install ffmpeg"
}

if [ "${1:-}" = "--setup-only" ]; then echo "Setup is complete."; exit 0; fi

answers() { curl -fs --max-time 2 "$url/config" >/dev/null 2>&1; }
open_page() { if command -v open >/dev/null; then open "$url"; else xdg-open "$url" >/dev/null 2>&1 || true; fi; }

if answers; then
  echo "Already running at $url"
  open_page
  exit 0
fi

echo "Starting. Keep this window open; press Ctrl+C to quit."
( for _ in $(seq 60); do sleep 0.5; if answers; then open_page; break; fi; done ) &
exec ./venv/bin/python app.py
