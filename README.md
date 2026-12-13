# Santa vs Aliens

![Santa drops a parcel toward a snowy chimney while Rudolph fires at a saucer](docs/assets/santa-vs-aliens-cover.png)

*Santa vs Aliens* is a three-level arcade game written in Python with Pyxel. Fly Santa’s sleigh over three neighborhoods, drop presents onto rooftops and use Rudolph’s nose laser to shoot down UFOs. A lit window means that house has its present. Chimneys earn extra points, but you still have to serve enough houses in each neighborhood to finish the route.

## Why this demo exists

I wanted the timing of a *Paperboy* delivery and the freedom to move around incoming fire in a side-scrolling shooter. From high above a house, you have time to dodge a saucer, but you have to drop the present early. Fly low and the chimney is easier to hit. So is the roof.

I also wanted a student to be able to hand someone the game and say, “Try changing that.” Pyxel lets the same project run on a desktop, on a web page and in the Code Maker browser editor. The settings at the top of `src/main.py` let a student change the controls, gift speed, scoring and quotas. The resource editor lets them repaint the sleigh. The game rules live in sibling modules that travel with their edits. [Game spec](docs/game-spec.md) · [Architecture](docs/architecture/README.md)

## Play or remix in a browser

[Open the arcade page](https://andrewphunter.github.io/santa-vs-aliens/) · [Play the game](https://andrewphunter.github.io/santa-vs-aliens/play/) · [Download the editable ZIP](https://andrewphunter.github.io/santa-vs-aliens/santa-vs-aliens.zip)

Open the arcade link your teacher or a classmate shared and choose **Play the game**. Click the player to start Pyxel, then press **Enter** at the title screen. The **arrow keys** steer the sleigh, **Z** drops a present and **X** fires Rudolph’s laser.

To change the game you just played, go back to the arcade page and choose **Download the project ZIP**. In Pyxel Code Maker, choose **Load → File**, select that ZIP and press **Run**. [Open Pyxel Code Maker](https://kitao.dev/pyxel/code-maker/) · [Try a remix](docs/technical-writeups/share-and-remix.md)

## Run the desktop game

From the repository root on macOS or Linux, run the following with uv installed. The project uses Python 3.14 and pins Pyxel to 3.0.6. [Install uv](https://docs.astral.sh/uv/getting-started/installation/)

```sh
./scripts/bootstrap.sh
uv run --locked pyxel run src/main.py
```

The desktop game uses the same controls. Press **Esc** to close it. To run the formatting, lint and integration checks, use `./scripts/check.sh`.

## Preview the site locally

To build the arcade page from the repository, run these commands with uv and rsync available.

```sh
./scripts/build-site.sh
uv run --locked python -m http.server 8000 --directory artifacts/site
```

Open the local page to try the player and download the editable project. The browser fetches the Pyxel runtime on startup. To build just the ZIP, run `./scripts/package.sh`. It writes `artifacts/santa-vs-aliens.zip`. [Local arcade page](http://localhost:8000/) · [GitHub Pages hosting instructions](docs/technical-writeups/hosting.md)

## Repository layout

| Location | What lives there |
| --- | --- |
| [src/](src/) | Student settings and entry point in [main.py](src/main.py), plus game rules, levels, rendering and audio. The sprite and sound bank, recordings and credits ship alongside the Python files. |
| [site/public/](site/public/) | Source for the arcade landing page, including the cover, gameplay still and web font. |
| [scripts/](scripts/) | Environment setup, checks, editable ZIP packaging and the static site build. |
| [tests/integration/](tests/integration/) | Gameplay rules, campaign progression and checks that the packaged project preserves student edits. |
| [docs/](docs/README.md) | Game spec, architecture, art direction, [asset research](docs/research/choosing-assets.md) and [technical writeups](docs/technical-writeups/README.md). |
| [.github/workflows/](.github/workflows/) | Automated checks and GitHub Pages deployment. |
| [licenses/](licenses/) | Upstream license texts copied into the game download and browser build. |
| [artifacts/](artifacts/) | Generated ZIP and playable site. Run the build to populate this directory. |

## License and credits

The original game code, project documentation, artwork and site code are released under the [MIT License](LICENSE). The following components retain their own notices and terms.

| Component | License and attribution |
| --- | --- |
| Pyxel 3.0.6 | MIT, copyright Takashi Kitao. [Pyxel’s original notice](licenses/Pyxel-MIT.txt) |
| Flight music | “Snowy Hill” (Short Loop) by PlayOnLoop.com, used under CC BY 4.0. The demo mixes it to mono, resamples it to 22.05 kHz and lowers it by 4 dB. [Licensed release](https://opengameart.org/content/nintendo-style-upbeat-music-loop-05) · [License text](licenses/CC-BY-4.0.txt) |
| Recorded sound effects | Kenney’s *Interface Sounds* and *Digital SFX Set*, and Kutejnikov’s *Explosion*, are CC0 1.0 releases. [Original files, sources and edits](src/CREDITS.txt) · [CC0 text](licenses/CC0-1.0.txt) |
| Website font | Barlow Condensed ExtraBold Italic, copyright The Barlow Project Authors, is distributed with the site under the [SIL Open Font License 1.1](site/public/fonts/OFL.txt). |

The browser loads Pyodide as part of the hosted runtime. Ruff is installed locally for development checks. Their upstream licenses are available with their distributions. [Pyodide license](https://github.com/pyodide/pyodide/blob/main/LICENSE) · [Ruff license](https://github.com/astral-sh/ruff/blob/0.17.7/LICENSE)
