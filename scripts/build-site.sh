#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/.."
./scripts/package.sh
cd artifacts
build=$(mktemp -d site-build.XXXXXX)
trap 'rm -rf "$build"' EXIT
cp -R ../site/public/. "$build/"
cp ../src/CREDITS.txt santa-vs-aliens.zip "$build/"
cp ../LICENSE "$build/LICENSE.txt"
cp -R ../licenses "$build/"
mkdir "$build/play"
(
    cd "$build/play"
    cp ../santa-vs-aliens.zip santa-vs-aliens.pyxapp
    uv run --locked pyxel app2html santa-vs-aliens.pyxapp
    mv santa-vs-aliens.html index.html
    rm santa-vs-aliens.pyxapp
)
mkdir -p site
rsync -a --delete "$build/" site/
