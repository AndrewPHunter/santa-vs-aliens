# How the Python game becomes a playable link

I wanted students to be able to send someone a game they had made. Asking the recipient to install Python would get in the way of that first playthrough. Pyxel can package the Python, artwork and recordings, then export a page that runs the package in a browser. That lets the website and the game live on the same static host.

## Try the published example

Start with the arcade page when sharing the demo with students. Choose **Play the game**, click the player, then press **Enter** to start Santa’s route. To try a remix, choose **Download the project ZIP** on the same page, open it in Pyxel Code Maker with **Load → File**, and press **Run**. [Live Santa vs Aliens arcade](https://andrewphunter.github.io/santa-vs-aliens/) · [Open Pyxel Code Maker](https://kitao.dev/pyxel/code-maker/)

The public repository includes the Python game, the editable sprite and sound bank, and the workflow that publishes both the player and the ZIP. [Santa vs Aliens on GitHub](https://github.com/AndrewPHunter/santa-vs-aliens)

## Run the game on a development machine

From the repository root, bootstrap the locked environment and point Pyxel at the same entry point Code Maker opens. The desktop build uses Python 3.14 and Pyxel 3.0.6. Press Enter at the title to start the first route. [Installing uv](https://docs.astral.sh/uv/getting-started/installation/)

```sh
./scripts/bootstrap.sh
uv run --locked pyxel run src/main.py
```

## Build and preview the browser edition

On macOS or Linux with uv and rsync available, run these commands from the repository root.

```sh
./scripts/build-site.sh
python3 -m http.server 8000 --directory artifacts/site
```

Open the local page and choose **Play the game**. Click the Pyxel startup screen, then press Enter at the game title. **Download the project ZIP** on the cover page gives a classmate the files to load into Code Maker. [Local preview](http://localhost:8000/) · [Remixing the download](share-and-remix.md)

The build uses the same archive twice. Pyxel writes one project folder with a marker that identifies `main.py` as the startup script. Code Maker reads it as a ZIP. For the player, the build gives a copy the `.pyxapp` extension and passes it to `pyxel app2html`. The resulting HTML embeds those archive bytes as base64. When a student changes a gift speed and rebuilds, the published player and the editable download therefore start with the same value. For the ZIP alone, run `./scripts/package.sh`. [Pyxel exporter](https://github.com/kitao/pyxel/blob/v3.0.6/python/pyxel/cli.py) · [Site build](../../scripts/build-site.sh)

## Publish the directory

In the GitHub repository, select **Settings → Pages → Build and deployment → Source → GitHub Actions**. A push to `main` or a manual run of **Publish game to GitHub Pages** checks the game, builds `artifacts/site/` and deploys that directory. The deployment URL opens the cover page. The relative path `play/` opens the game directly, including when the site sits under a fork’s repository name. [Repository workflow](../../.github/workflows/pages.yml) · [GitHub Pages workflow documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)

The game files come from the static host. The exported player still fetches its versioned Pyxel loader from `kitao.dev` and Pyodide dependencies from `cdn.jsdelivr.net`. The published player and a remix of its downloadable ZIP both ran in desktop Chrome. To establish that the same links work for a student on a managed Chromebook, the device check is to start a route, listen for a delivery, download the ZIP and load it in Code Maker using the student account. [Versioned loader](https://kitao.dev/pyxel/3.0.6/pyxel.js)
