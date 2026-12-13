#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/.."
uv run --locked ruff format --check
uv run --locked ruff check
uv run --locked python -m unittest discover -s tests/integration
