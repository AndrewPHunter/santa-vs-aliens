# Development

The desktop environment uses Python 3.14 and Pyxel 3.0.6 to match the hosted
Code Maker runtime. The browser supplies its own interpreter and engine.

Run these commands from the repository root with uv on your PATH.

| Command | Purpose |
| --- | --- |
| `./scripts/bootstrap.sh` | Create the virtual environment from `uv.lock` |
| `uv run pyxel run src/santa-vs-aliens/main.py` | Open the game locally (Esc to close) |
| `uv run pyxel edit src/santa-vs-aliens/my_resource.pyxres` | Open the resource editor locally |
| `./scripts/package.sh` | Build `artifacts/santa-vs-aliens.zip` for Code Maker |
| `./scripts/check.sh` | Check formatting, lint Python, package, and smoke-test the archive |

## Bring a browser edit back to the repo

In Code Maker choose **Save → File** and extract the downloaded ZIP in a
temporary directory. Copy the edited `main.py` and/or `my_resource.pyxres`
from its project folder into `src/santa-vs-aliens/`. Review the changes, then
run `./scripts/check.sh` to rebuild the ZIP from the updated source.
