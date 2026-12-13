# Local development

Run these commands from the repository root. The lockfile pins Pyxel 3.0.6 for desktop development and HTML export. The hosted Code Maker editor supplies its own runtime. [Install uv](https://docs.astral.sh/uv/getting-started/installation/)

| Task | Command |
| --- | --- |
| Create the Python 3.14 environment | `./scripts/bootstrap.sh` |
| Run the game locally | `uv run --locked pyxel run src/main.py` |
| Open the sprite and sound editor | `uv run --locked pyxel edit src/my_resource.pyxres` |
| Build the editable ZIP | `./scripts/package.sh` |
| Build the arcade site and HTML player | `./scripts/build-site.sh` |
| Run formatting, lint, rule and packaged-project checks | `./scripts/check.sh` |

To bring a Code Maker change back, choose **Save → File** and extract the downloaded ZIP in a temporary directory. Compare the project files to `src/`. Copy the edited entry point, resource bank or other changed assets into the repository, review the diff and run the checks.
