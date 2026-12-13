import runpy
import subprocess
import tempfile
import unittest
from contextlib import chdir
from functools import partial
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import pyxel

ROOT = Path(__file__).resolve().parents[2]


class CodeMakerProjectTest(unittest.TestCase):
    def test_packaged_project_loads_and_draws_a_frame(self):
        subprocess.run([ROOT / "scripts/package.sh"], cwd=ROOT, check=True)
        with tempfile.TemporaryDirectory() as tmp:
            with ZipFile(ROOT / "artifacts/santa-vs-aliens.zip") as archive:
                archive.extractall(tmp)

            (project,) = Path(tmp).iterdir()
            self.assertTrue((project / "main.py").is_file())
            self.assertTrue((project / "my_resource.pyxres").is_file())
            startup = (project / ".pyxapp_startup_script").read_text()
            self.assertEqual(startup, "main.py")

            def run_one_frame(update, draw):
                update()
                draw()

            with (
                chdir(project),
                patch.object(pyxel, "init", partial(pyxel.init, headless=True)),
                patch.object(pyxel, "run", side_effect=run_one_frame) as run,
            ):
                runpy.run_path(startup, run_name="__main__")
                run.assert_called_once()
