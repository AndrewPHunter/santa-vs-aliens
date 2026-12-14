import runpy
import subprocess
import sys
import tempfile
import unittest
from contextlib import chdir
from functools import partial
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import pyxel

ROOT = Path(__file__).resolve().parents[2]

EXPECTED_MODULES = (
    "main.py",
    "settings.py",
    "levels.py",
    "game.py",
    "highscores.py",
    "render.py",
    "audio.py",
)

EXPECTED_AUDIO_FILES = (
    "audio/snowy_hill.wav",
    "audio/drop_001.ogg",
    "audio/confirmation_001.ogg",
    "audio/confirmation_002.ogg",
    "audio/laser4.wav",
    "audio/explosion.wav",
)

EXPECTED_SPRITE_REGIONS = (
    (0, 0, 0, 32, 16, "santa_frame_0"),
    (0, 32, 0, 32, 16, "santa_frame_1"),
    (0, 0, 16, 16, 8, "saucer_frame_0"),
    (0, 16, 16, 16, 8, "saucer_frame_1"),
    (0, 0, 24, 8, 8, "gift_frame_0"),
    (0, 8, 24, 8, 8, "gift_frame_1"),
    (0, 0, 32, 16, 16, "ufo_exp_0"),
    (0, 16, 32, 16, 16, "ufo_exp_1"),
    (0, 32, 32, 16, 16, "ufo_exp_2"),
    (0, 0, 48, 8, 8, "spark_0"),
    (0, 8, 48, 8, 8, "spark_1"),
    (0, 16, 48, 8, 8, "spark_2"),
    (0, 0, 56, 32, 24, "sleigh_death_0"),
    (0, 32, 56, 32, 24, "sleigh_death_1"),
    (0, 64, 56, 32, 24, "sleigh_death_2"),
    (0, 96, 56, 32, 24, "sleigh_death_3"),
    (0, 0, 80, 8, 8, "bolt_0"),
    (0, 8, 80, 8, 8, "bolt_1"),
    (0, 0, 88, 16, 8, "charging_saucer_0"),
    (0, 16, 88, 16, 8, "charging_saucer_1"),
    (1, 0, 0, 32, 32, "house_cottage"),
    (1, 32, 0, 32, 32, "house_townhouse"),
    (1, 64, 0, 32, 32, "house_tower"),
)


def _clear_project_modules() -> None:
    for name in (
        "settings",
        "levels",
        "highscores",
        "game",
        "render",
        "audio",
        "main",
    ):
        sys.modules.pop(name, None)


class CodeMakerProjectTest(unittest.TestCase):
    def test_packaged_project_modules_assets_active_victory_and_endings(self) -> None:
        subprocess.run([ROOT / "scripts/package.sh"], cwd=ROOT, check=True)
        with tempfile.TemporaryDirectory() as tmp:
            with ZipFile(ROOT / "artifacts/santa-vs-aliens.zip") as archive:
                archive.extractall(tmp)

            (project,) = Path(tmp).iterdir()
            for mod in EXPECTED_MODULES:
                self.assertTrue((project / mod).is_file(), f"Missing {mod}")
            self.assertTrue((project / "my_resource.pyxres").is_file())
            self.assertTrue((project / "CREDITS.txt").is_file())
            credits_text = (project / "CREDITS.txt").read_text()
            self.assertIn("PlayOnLoop.com", credits_text)
            self.assertIn("CC BY 4.0", credits_text)
            self.assertIn("Kenney", credits_text)
            self.assertIn("Kutejnikov", credits_text)

            for rel in EXPECTED_AUDIO_FILES:
                self.assertTrue((project / rel).is_file(), f"Missing {rel}")

            startup = (project / ".pyxapp_startup_script").read_text()
            self.assertEqual(startup, "main.py")

            def run_packaged_checks(update, draw):
                for bank, x0, y0, w, h, label in EXPECTED_SPRITE_REGIONS:
                    img = pyxel.images[bank]
                    pixels = sum(
                        1
                        for dy in range(h)
                        for dx in range(w)
                        if img.pget(x0 + dx, y0 + dy) != 0
                    )
                    self.assertGreater(pixels, 0, f"Empty sprite region: {label}")

                # Draw title frame
                update()
                draw()

                g_mod = sys.modules["game"]
                h_mod = sys.modules["highscores"]
                r_mod = sys.modules["render"]
                a_mod = sys.modules["audio"]
                main_ns = update.__globals__
                state = main_ns["GAME"]
                # Keep test runs isolated from the host user_data_dir
                state.high_score_store = h_mod.MemoryHighScoreStore()
                state.high_scores = []

                # Confirm sibling modules loaded from extracted ZIP directory
                self.assertEqual(
                    Path(g_mod.__file__).resolve().parent, project.resolve()
                )

                # Start campaign, test Pause/Resume, and play an active winning run
                g_mod.step_game(state, g_mod.Controls(enter=True))
                self.assertEqual(state.mode, "playing")
                ev_p = g_mod.step_game(state, g_mod.Controls(pause=True))
                a_mod.dispatch_audio(ev_p, True)
                self.assertEqual(state.mode, "paused")
                r_mod.draw_game(state)
                ev_r = g_mod.step_game(state, g_mod.Controls(pause=True))
                a_mod.dispatch_audio(ev_r, True)
                self.assertEqual(state.mode, "playing")
                r_mod.draw_game(state)

                for lvl in range(3):
                    self.assertEqual(state.level_index, lvl)
                    level_def = state.current_level()
                    dropped_houses: set[int] = set()
                    for _ in range(2000):
                        if state.mode not in ("playing", "dying"):
                            break
                        ctrl = g_mod.Controls()
                        if state.mode == "playing":
                            threats = [
                                b.y
                                for b in state.bolts
                                if b.alive
                                and state.sleigh.x - 4 < b.x < state.sleigh.x + 76
                            ] + [
                                u.y + 4
                                for u in state.ufos
                                if u.alive
                                and state.sleigh.x - 6 < u.x < state.sleigh.x + 72
                            ]
                            target_y = 34.0
                            if threats:
                                target_y = max(
                                    (16.0, 34.0, 50.0),
                                    key=lambda cy: min(
                                        abs(ty - (cy + 8)) for ty in threats
                                    ),
                                )
                            if state.sleigh.y > target_y + 2:
                                ctrl.up = True
                            elif state.sleigh.y < target_y - 2:
                                ctrl.down = True
                            if any(
                                u.alive
                                and u.x > state.sleigh.x + 28
                                and abs((u.y + 4) - (state.sleigh.y + 6)) < 7
                                for u in state.ufos
                            ):
                                ctrl.fire = True
                            rx = state.sleigh.x + g_mod.GIFT_RELEASE_ANCHOR[0]
                            ry = state.sleigh.y + g_mod.GIFT_RELEASE_ANCHOR[1]
                            for h_idx, house in enumerate(state.houses):
                                if h_idx in dropped_houses or house.served:
                                    continue
                                fall_ticks = max(
                                    1.0,
                                    (house.y + 12.0 - ry) / state.settings.gift_speed_y,
                                )
                                hx_land = (
                                    house.route_x - state.distance
                                ) - level_def.scroll_speed * fall_ticks
                                if abs((hx_land + 16.0) - rx) <= 2.0:
                                    ctrl.drop = True
                                    dropped_houses.add(h_idx)
                                    break
                        ev = g_mod.step_game(state, ctrl)
                        a_mod.dispatch_audio(ev, True)
                        if state.tick % 40 == 0:
                            r_mod.draw_game(state)

                    if lvl < 2:
                        self.assertEqual(state.mode, "level_clear")
                        r_mod.draw_game(state)
                        ev = g_mod.step_game(state, g_mod.Controls(enter=True))
                        a_mod.dispatch_audio(ev, True)
                    else:
                        self.assertEqual(state.mode, "victory")
                        self.assertTrue(state.entering_initials)
                        r_mod.draw_game(state)
                        # Enter initials "ACE" and save to high-score board
                        for ch in "ACE":
                            g_mod.step_game(state, g_mod.Controls(typed_char=ch))
                        ev_save = g_mod.step_game(state, g_mod.Controls(enter=True))
                        a_mod.dispatch_audio(ev_save, True)
                        self.assertFalse(state.entering_initials)
                        self.assertEqual(state.high_scores[0].initials, "ACE")
                        r_mod.draw_game(state)

                # Restart from victory (after saving initials)
                ev = g_mod.step_game(state, g_mod.Controls(enter=True))
                a_mod.dispatch_audio(ev, True)
                self.assertEqual(state.mode, "playing")
                self.assertEqual(state.level_index, 0)
                self.assertEqual(state.score, 0)
                self.assertEqual(state.lives, 3)

                # Exercise dying + last-life game over drawing
                state.lives = 1
                state.bolts.append(
                    g_mod.Bolt(
                        x=state.sleigh.x + 16,
                        y=state.sleigh.y + 8,
                        prev_x=state.sleigh.x + 16,
                        prev_y=state.sleigh.y + 8,
                        speed_x=3.0,
                    )
                )
                g_mod.step_game(state, g_mod.Controls())
                self.assertEqual(state.mode, "dying")
                r_mod.draw_game(state)
                for _ in range(23):
                    g_mod.step_game(state, g_mod.Controls())
                self.assertEqual(state.mode, "game_over")
                r_mod.draw_game(state)

            saved_path = list(sys.path)
            _clear_project_modules()
            sys.path.insert(0, str(project))
            try:
                init_fn = (
                    (lambda *a, **kw: None)
                    if getattr(pyxel, "width", 0) > 0
                    else partial(pyxel.init, headless=True)
                )
                with (
                    chdir(project),
                    patch.object(pyxel, "init", init_fn),
                    patch.object(pyxel, "run", side_effect=run_packaged_checks) as run,
                ):
                    runpy.run_path(startup, run_name="__main__")
                    run.assert_called_once()
            finally:
                sys.path[:] = saved_path
                _clear_project_modules()

    def test_disposable_zip_rebind_tuning_and_sprite_round_trip(self) -> None:
        """Verify key rebind, tuning edit, sprite pixel, modules, audio, and credits survive re-archiving."""
        subprocess.run([ROOT / "scripts/package.sh"], cwd=ROOT, check=True)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            edit_dir = tmp_path / "edit"
            reload_dir = tmp_path / "reload"
            saved_zip = tmp_path / "saved-copy.zip"

            with ZipFile(ROOT / "artifacts/santa-vs-aliens.zip") as archive:
                archive.extractall(edit_dir)
            (project,) = edit_dir.iterdir()

            # Apply mixed key rebinds, GIFT_SPEED_Y = 0, and roof-score edit in main.py
            main_py = project / "main.py"
            src = main_py.read_text()
            self.assertIn("KEY_UP = pyxel.KEY_UP", src)
            self.assertIn("KEY_DROP = pyxel.KEY_Z", src)
            self.assertIn("KEY_FIRE = pyxel.KEY_X", src)
            self.assertIn("GIFT_SPEED_Y = 2.5", src)
            self.assertIn("SCORE_ROOF = 100", src)
            main_py.write_text(
                src.replace("KEY_UP = pyxel.KEY_UP", "KEY_UP = pyxel.KEY_W")
                .replace("KEY_DROP = pyxel.KEY_Z", "KEY_DROP = pyxel.KEY_SPACE")
                .replace("KEY_FIRE = pyxel.KEY_X", "KEY_FIRE = pyxel.KEY_LSHIFT")
                .replace("GIFT_SPEED_Y = 2.5", "GIFT_SPEED_Y = 0")
                .replace("SCORE_ROOF = 100", "SCORE_ROOF = 123")
            )

            # Edit pixel (2, 1) in Bank 0 of my_resource.pyxres
            if getattr(pyxel, "width", 0) == 0:
                pyxel.init(160, 120, headless=True)
            res_path = project / "my_resource.pyxres"
            pyxel.load(str(res_path))
            pyxel.images[0].pset(2, 1, 10)
            pyxel.save(str(res_path))

            # Repackage into a fresh ZIP and reload in a separate directory
            with ZipFile(saved_zip, "w") as out_zip:
                for path in sorted(project.rglob("*")):
                    if path.is_file():
                        out_zip.write(path, path.relative_to(edit_dir))

            with ZipFile(saved_zip) as archive:
                archive.extractall(reload_dir)
            (reloaded,) = reload_dir.iterdir()

            for mod in EXPECTED_MODULES:
                self.assertTrue((reloaded / mod).is_file(), f"Lost {mod}")
            for rel in EXPECTED_AUDIO_FILES:
                self.assertTrue((reloaded / rel).is_file(), f"Lost {rel}")
            self.assertTrue((reloaded / "CREDITS.txt").is_file())

            def verify_reloaded(update, draw):
                self.assertEqual(pyxel.images[0].pget(2, 1), 10)
                s_mod = sys.modules["settings"]
                g_mod = sys.modules["game"]
                l_mod = sys.modules["levels"]
                main_ns = update.__globals__
                cfg = main_ns["SETTINGS"]
                self.assertEqual(cfg.key_up, pyxel.KEY_W)
                self.assertEqual(cfg.key_drop, pyxel.KEY_SPACE)
                self.assertEqual(cfg.key_fire, pyxel.KEY_LSHIFT)
                self.assertEqual(cfg.gift_speed_y, 0)
                self.assertEqual(cfg.score_roof, 123)
                self.assertEqual(
                    s_mod.controls_hint_lines(cfg),
                    (
                        "FLY U:W D:DOWN L:LEFT R:RIGHT",
                        "GIFT:SPACE  LASER:LSHIFT  PAUSE:P",
                    ),
                )

                # Confirm old keys Z/X do not drop/fire and new keys SPACE/LSHIFT/W do
                with (
                    patch.object(pyxel, "btn", side_effect=lambda k: k == pyxel.KEY_W),
                    patch.object(
                        pyxel,
                        "btnp",
                        side_effect=lambda k: k in (pyxel.KEY_Z, pyxel.KEY_X),
                    ),
                ):
                    c_old = main_ns["read_controls"](cfg)
                    self.assertTrue(c_old.up)
                    self.assertFalse(c_old.drop)
                    self.assertFalse(c_old.fire)
                with (
                    patch.object(pyxel, "btn", return_value=False),
                    patch.object(
                        pyxel,
                        "btnp",
                        side_effect=lambda k: k in (pyxel.KEY_SPACE, pyxel.KEY_LSHIFT),
                    ),
                ):
                    c_new = main_ns["read_controls"](cfg)
                    self.assertTrue(c_new.drop)
                    self.assertTrue(c_new.fire)

                # Confirm stationary gift (GIFT_SPEED_Y = 0) does not stall route end
                state = main_ns["GAME"]
                g_mod.start_new_campaign(state)
                state.level_deliveries = state.current_level().quota
                last_right = max(
                    h.route_x + l_mod.HOUSE_PROFILES[h.variant].max_delivery_x
                    for h in state.houses
                )
                state.distance = last_right - 4.0
                state.next_ufo_index = len(state.current_level().ufo_spawns)
                state.sleigh.x, state.sleigh.y = 40.0, 22.0
                g_mod.step_game(state, g_mod.Controls(drop=True))
                for _ in range(s_mod.ROUTE_END_MAX_TICKS + 15):
                    if state.mode != s_mod.MODE_PLAYING:
                        break
                    g_mod.step_game(state, g_mod.Controls(drop=True))
                self.assertEqual(state.mode, s_mod.MODE_LEVEL_CLEAR)
                draw()

            saved_path = list(sys.path)
            _clear_project_modules()
            sys.path.insert(0, str(reloaded))
            try:
                with (
                    chdir(reloaded),
                    patch.object(pyxel, "init", lambda *a, **kw: None),
                    patch.object(pyxel, "run", side_effect=verify_reloaded) as run,
                ):
                    runpy.run_path("main.py", run_name="__main__")
                    run.assert_called_once()
            finally:
                sys.path[:] = saved_path
                _clear_project_modules()
