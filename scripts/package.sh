#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/../artifacts"
uv run --locked pyxel package ../src/santa-vs-aliens ../src/santa-vs-aliens/main.py
mv santa-vs-aliens.pyxapp santa-vs-aliens.zip
