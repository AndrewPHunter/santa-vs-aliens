#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/.."
root=$(pwd)
# Pyxel uses the input directory name as the project name inside the archive.
build=$(mktemp -d "$root/artifacts/package.XXXXXX")
trap 'rm -rf "$build"' EXIT
cp -R src "$build/santa-vs-aliens"
cp LICENSE "$build/santa-vs-aliens/LICENSE.txt"
cp -R licenses "$build/santa-vs-aliens/"
cd "$build"
uv run --locked pyxel package santa-vs-aliens santa-vs-aliens/main.py
mv santa-vs-aliens.pyxapp "$root/artifacts/santa-vs-aliens.zip"
