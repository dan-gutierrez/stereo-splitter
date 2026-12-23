#!/bin/bash
# Double-click me on a Mac. The work happens in start.sh.
cd "$(dirname "$0")" || exit 1
./start.sh || read -n 1 -s -r -p "Press any key to close this window."
