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

EXPECTED_AUDIO_FILES = (
    "audio/snowy_hill.wav",
    "audio/drop_001.ogg",
    "audio/confirmation_001.ogg",
    "audio/confirmation_002.ogg",
    "audio/laser4.wav",
    "audio/explosion.wav",
)

EXPECTED_SPRITE_REGIONS = (
    # (bank, x, y, w, h, label)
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


class CodeMakerProjectTest(unittest.TestCase):
    def test_packaged_project_assets_levels_and_endings(self) -> None:
        subprocess.run([ROOT / "scripts/package.sh"], cwd=ROOT, check=True)
        with tempfile.TemporaryDirectory() as tmp:
            with ZipFile(ROOT / "artifacts/santa-vs-aliens.zip") as archive:
                archive.extractall(tmp)

            (project,) = Path(tmp).iterdir()
            self.assertTrue((project / "main.py").is_file())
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

            captured_ns: dict[str, object] = {}

            def run_packaged_checks(update, draw):
                # Verify all sprite cells in my_resource.pyxres are populated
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

                # Exercise all 3 levels, dying, victory, game over, and restart
                g = update.__globals__
                captured_ns["globals"] = g
                state = g["GAME"]
                step = g["step_game"]
                draw_game = g["draw_game"]
                controls_cls = g["Controls"]

                # Start campaign from title
                step(state, controls_cls(enter=True))
                self.assertEqual(state.mode, "playing")
                self.assertEqual(state.level_index, 0)
                draw_game(state)

                # Play through all 3 levels by aiming over houses and shooting/dodging UFOs
                for lvl in range(3):
                    self.assertEqual(state.level_index, lvl)
                    level_def = state.current_level()
                    dropped_houses: set[int] = set()
                    for _ in range(1800):
                        if state.mode not in ("playing", "dying"):
                            break
                        ctrl = controls_cls()
                        if state.mode == "playing":
                            # Dodge incoming bolts and UFO hulls by picking the clear lane
                            threats = [
                                (b.y, b.x)
                                for b in state.bolts
                                if b.alive
                                and state.sleigh.x - 4 < b.x < state.sleigh.x + 68
                            ] + [
                                (u.y + 4, u.x)
                                for u in state.ufos
                                if u.alive
                                and state.sleigh.x - 6 < u.x < state.sleigh.x + 64
                            ]
                            target_y = 36.0
                            if threats:
                                # Pick the y in {18, 38, 54} furthest from nearest threat
                                best = max(
                                    (18.0, 38.0, 54.0),
                                    key=lambda cy: min(
                                        abs(ty - (cy + 8)) for ty, _ in threats
                                    ),
                                )
                                target_y = best
                            if state.sleigh.y > target_y + 2:
                                ctrl.up = True
                            elif state.sleigh.y < target_y - 2:
                                ctrl.down = True
                            if any(
                                u.alive
                                and u.x > state.sleigh.x + 28
                                and abs((u.y + 4) - (state.sleigh.y + 6)) < 8
                                for u in state.ufos
                            ):
                                ctrl.fire = True
                            # Predict release lead for each unserved house
                            release_x = state.sleigh.x + g["GIFT_RELEASE_ANCHOR"][0]
                            release_y = state.sleigh.y + g["GIFT_RELEASE_ANCHOR"][1]
                            for h_idx, house in enumerate(state.houses):
                                if h_idx in dropped_houses or house.served:
                                    continue
                                fall_ticks = max(
                                    1.0,
                                    (house.y + 11.0 - release_y) / g["GIFT_SPEED_Y"],
                                )
                                hx_now = house.route_x - state.distance
                                hx_land = hx_now - level_def.scroll_speed * fall_ticks
                                if abs((hx_land + 16.0) - release_x) <= 2.5:
                                    ctrl.drop = True
                                    dropped_houses.add(h_idx)
                                    break
                        ev = step(state, ctrl)
                        g["dispatch_audio"](ev, True)
                        if state.tick % 40 == 0:
                            draw_game(state)

                    if lvl < 2:
                        self.assertEqual(
                            state.mode,
                            "level_clear",
                            f"Expected level_clear on level {lvl + 1}, got {state.mode} "
                            f"(deliveries {state.level_deliveries}/{level_def.quota})",
                        )
                        draw_game(state)
                        ev = step(state, controls_cls(enter=True))
                        g["dispatch_audio"](ev, True)
                    else:
                        self.assertEqual(
                            state.mode,
                            "victory",
                            f"Expected victory on level 3, got {state.mode} "
                            f"(deliveries {state.level_deliveries}/{level_def.quota})",
                        )
                        draw_game(state)

                # Exercise restart from victory
                ev = step(state, controls_cls(enter=True))
                g["dispatch_audio"](ev, True)
                self.assertEqual(state.mode, "playing")
                self.assertEqual(state.level_index, 0)
                self.assertEqual(state.score, 0)
                self.assertEqual(state.lives, 3)

                # Exercise dying + game over drawing
                state.lives = 1
                state.bolts.append(
                    g["Bolt"](
                        x=state.sleigh.x + 16,
                        y=state.sleigh.y + 8,
                        prev_x=state.sleigh.x + 16,
                        prev_y=state.sleigh.y + 8,
                        speed_x=3.0,
                    )
                )
                step(state, controls_cls())
                self.assertEqual(state.mode, "dying")
                draw_game(state)
                for _ in range(23):
                    step(state, controls_cls())
                self.assertEqual(state.mode, "game_over")
                draw_game(state)

            with (
                chdir(project),
                patch.object(pyxel, "init", partial(pyxel.init, headless=True)),
                patch.object(pyxel, "run", side_effect=run_packaged_checks) as run,
            ):
                runpy.run_path(startup, run_name="__main__")
                run.assert_called_once()
                self.assertIn("globals", captured_ns)
