# Santa vs Aliens

![Santa drops a gift toward a chimney while Rudolph fires his nose laser at a startled alien pilot](docs/assets/santa-vs-aliens-cover.png)

A small Python game project for exploring Pyxel Code Maker on school Chromebooks.
The starter opens a 160 × 120 title screen.

## Run on a development machine

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run
these commands from the repository root.

```sh
./scripts/bootstrap.sh
uv run pyxel run src/santa-vs-aliens/main.py
```

## Run in a browser

Run `./scripts/package.sh` on the development machine. On the Chromebook, open
[Pyxel Code Maker](https://kitao.dev/pyxel/code-maker/), choose **Load → File**,
select `artifacts/santa-vs-aliens.zip`, and press **Run**. Change the title in the
code editor and run it again to see the edit.

## Layout

| Path | Purpose |
| --- | --- |
| `src/santa-vs-aliens/` | Python entry point, editable Pyxel resource bank, packaged audio, and [audio credits](src/santa-vs-aliens/CREDITS.txt) |
| `scripts/` | Set up the environment, package the game, and run checks |
| `tests/integration/` | Exercise the packaged project with the Pyxel runtime |
| `docs/` | Architecture, development instructions, research, and technical writeups |
| `research-raw/` | Local research material and working notes |
| `artifacts/` | Generated Code Maker ZIP |

Give Neon the [one-shot build prompt](docs/neon-brief.md) for the full three-level campaign. Start with the [game spec](docs/game-spec.md) and [Pyxel architecture](docs/architecture/README.md). Neon’s asset briefs cover [sprite generation and art direction](docs/art-direction.md) and [music, sound effects, and credits](docs/research/README.md). The [development guide](docs/development/README.md) covers running and packaging the demo.
