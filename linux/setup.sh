#!/usr/bin/env bash
# Sets up AIO Player on Linux:   bash linux/setup.sh
set -e
cd "$(dirname "$(readlink -f "$0")")/.."
if ! python3 -c 'import ensurepip, venv' >/dev/null 2>&1; then
    echo "Please install Python 3 with venv first (Debian/Ubuntu: sudo apt-get install python3-venv)."
    exit 1
fi
if ! { ldconfig -p 2>/dev/null || /sbin/ldconfig -p; } | grep -q 'libxcb-cursor\.so\.0'; then
    echo "The window also needs the xcb-cursor library (Debian/Ubuntu: sudo apt-get install libxcb-cursor0)."
fi
echo "Installing the Python packages (a few hundred MB)..."
python3 -m venv --clear .venv
.venv/bin/python -m pip install --quiet --upgrade pip
.venv/bin/python -m pip install --quiet mutagen 'pywebview[qt]'
echo "Done. Start it with:  bash linux/start.sh"
