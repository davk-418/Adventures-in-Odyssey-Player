#!/bin/bash
cd "$(dirname "$0")/.."
[ -x .venv/bin/python ] || { echo "Run mac/setup.sh first."; exit 1; }
exec .venv/bin/python -B app/aio_player.py "$@"
