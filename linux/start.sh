#!/usr/bin/env bash
# Add --browser to play in your web browser instead (needed for M4A and M4B files).
ROOT="$(dirname "$(dirname "$(readlink -f "$0")")")"
export PYWEBVIEW_GUI=qt
[ -x "$ROOT/.venv/bin/python" ] || { echo "Run this first:  bash linux/setup.sh"; exit 1; }
exec "$ROOT/.venv/bin/python" -B "$ROOT/app/aio_player.py" "$@"
