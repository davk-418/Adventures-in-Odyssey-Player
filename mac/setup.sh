#!/bin/bash
# Sets up AIO Player on a Mac. In Terminal, type "bash " (with the space), drag this file in, press Return.
set -e
cd "$(dirname "$0")/.."
PY=""
for name in python3.13 python3.12 python3.11 python3.10 python3.14 python3; do
    found="$(command -v "$name" 2>/dev/null)" || continue
    [ "$found" = /usr/bin/python3 ] && ! xcode-select -p >/dev/null 2>&1 && continue
    if "$found" -c 'import sys, venv, ensurepip; sys.exit(sys.version_info < (3, 10))' >/dev/null 2>&1; then PY="$found"; break; fi
done
[ -n "$PY" ] || { echo "Python 3.10 or newer is needed. Get it from https://www.python.org/downloads/"; exit 1; }
echo "Installing the Python packages..."
"$PY" -m venv --clear .venv
.venv/bin/python -m pip install --quiet --upgrade pip
.venv/bin/python -m pip install --quiet mutagen pywebview
echo "Done. Start it with:  bash mac/start.sh"
