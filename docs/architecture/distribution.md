# Packaging and browser delivery

Build both browser editions from the contents of `src/`. The game needs sibling Python modules, `my_resource.pyxres`, the `audio/` directory and `CREDITS.txt`. Use project-local asset paths and import sibling modules by name so both resolve on a developer’s machine and after extraction in Code Maker. Put the landing page and its art in `site/public/`, outside the game archive.

## One archive supplies both links

1. Stage `src/` in a temporary directory named `santa-vs-aliens`. Pyxel takes the project name from that directory. Package it with `main.py` as the startup script. The ZIP must contain one game folder with its startup marker and runtime files. [Packaging script](../../scripts/package.sh)
2. Use that ZIP as the editable download. Give a copy the `.pyxapp` extension and pass it to `pyxel app2html`. Place the generated player at `play/index.html`. The bytes embedded in the player must match the ZIP offered beside it. [Site build](../../scripts/build-site.sh)
3. Assemble the landing page, player, download and credits under `artifacts/site/`. Use relative URLs for local files so a fork can publish under a different repository name. Keep the engine version pinned for the export. The hosted editor has its own release cycle. [Pages workflow](../../.github/workflows/pages.yml)

## Checks at the boundary

A passing simulation test cannot catch a missing WAV or an import that only works from the repository. Exercise the extracted project, load its bank and run its callbacks. For a change to the editing workflow, load the ZIP in Code Maker, rebind a key or edit a pixel, save the file and reopen it. For a site change, follow Play and download the ZIP under a repository-prefixed URL. These checks exercise three different things a student depends on. [Packaged project tests](../../tests/integration/test_code_maker.py) · [Hosting and preview](../technical-writeups/hosting.md)
