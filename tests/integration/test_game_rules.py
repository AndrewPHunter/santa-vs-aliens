"""Comprehensive unit, regression, and campaign tests for Santa vs Aliens."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, PropertyMock, patch

import pyxel

ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import game as G
import highscores as H
import levels as L
import main as M
import render as R
import settings as S


def _ensure_pyxel() -> None:
    if getattr(pyxel, "width", 0) == 0:
        pyxel.init(S.SCREEN_W, S.SCREEN_H, headless=True)
    pyxel.load(str(SRC_DIR / "my_resource.pyxres"))


def _playing_state(level_index: int = 0, cfg: S.Settings | None = None) -> G.GameState:
    state = G.GameState(settings=cfg or S.Settings())
    G.start_new_campaign(state)
    if level_index != 0:
        G.load_level(state, level_index)
    return state


def _run_fixed_lane(
    target_y: int, *, re_descend: bool = False, tap_period: int = 15
) -> G.GameState:
    state = G.GameState(settings=S.Settings())
    G.start_new_campaign(state)
    for _ in range(3):
        t = 0
        reached = False
        while state.mode in (S.MODE_PLAYING, S.MODE_DYING) and t < 2000:
            ctrl = G.Controls()
            if state.mode == S.MODE_PLAYING:
                if (not reached) or re_descend:
                    if state.sleigh.y < target_y:
                        ctrl.down = True
                    elif state.sleigh.y > target_y:
                        ctrl.up = True
                    else:
                        reached = True
                if t % tap_period == 0:
                    ctrl.drop = True
            G.step_game(state, ctrl)
            t += 1
        if state.mode == S.MODE_LEVEL_CLEAR:
            G.step_game(state, G.Controls(enter=True))
        else:
            break
    return state


class GameplayRulesTest(unittest.TestCase):
    def test_simultaneous_steering_drop_and_fire(self) -> None:
        state = _playing_state()
        x0, y0 = state.sleigh.x, state.sleigh.y
        events = G.step_game(
            state,
            G.Controls(right=True, down=True, drop=True, fire=True),
        )
        self.assertEqual(state.sleigh.x, x0 + state.settings.player_speed_x)
        self.assertEqual(state.sleigh.y, y0 + state.settings.player_speed_y)
        self.assertEqual(len(state.gifts), 1)
        self.assertEqual(len(state.lasers), 1)
        self.assertIn("gift_drop", events)
        self.assertIn("laser_fire", events)

        gx = state.gifts[0].x
        G.step_game(state, G.Controls(left=True))
        self.assertEqual(state.gifts[0].x, gx)

    def test_300_point_scoring_example_and_duplicate_delivery(self) -> None:
        """1 roof (100) + 1 chimney (150) + 2 UFO laser kills (50) = 300, 2 served."""
        state = _playing_state()
        state.houses = [
            G.House(route_x=60.0, y=88.0, variant=0),
            G.House(route_x=110.0, y=88.0, variant=0),
        ]
        state.ufos = [
            G.Ufo(
                x=90.0,
                y=30.0,
                prev_x=90.0,
                prev_y=30.0,
                base_y=30.0,
                speed_x=1.0,
                pattern="straight",
                weave_amp=0.0,
                weave_freq=0.0,
                weave_phase=0.0,
                can_fire=False,
            ),
            G.Ufo(
                x=115.0,
                y=45.0,
                prev_x=115.0,
                prev_y=45.0,
                base_y=45.0,
                speed_x=1.0,
                pattern="straight",
                weave_amp=0.0,
                weave_freq=0.0,
                weave_phase=0.0,
                can_fire=False,
            ),
        ]
        state.gifts = [
            G.Gift(x=74.0, y=97.0, prev_x=74.0, prev_y=97.0),
            G.Gift(x=133.0, y=94.0, prev_x=133.0, prev_y=94.0),
        ]
        state.lasers = [
            G.Laser(x=85.0, y=34.0, prev_x=85.0, prev_y=34.0),
            G.Laser(x=110.0, y=49.0, prev_x=110.0, prev_y=49.0),
        ]
        events = G.step_game(state, G.Controls())
        self.assertEqual(state.score, 300)
        self.assertEqual(state.level_deliveries, 2)
        self.assertEqual(state.total_deliveries, 2)
        self.assertEqual(state.total_chimneys, 1)
        self.assertEqual(state.total_ufos, 2)
        self.assertTrue(state.houses[0].served)
        self.assertTrue(state.houses[1].served)
        self.assertIn("roof_delivery", events)
        self.assertIn("chimney_delivery", events)
        self.assertEqual(events.count("ufo_explosion"), 2)

        # Duplicate gift onto already-served house 0 scores 0 and retires the gift
        state.gifts.append(G.Gift(x=73.0, y=97.0, prev_x=73.0, prev_y=97.0))
        events2 = G.step_game(state, G.Controls())
        self.assertEqual(state.score, 300)
        self.assertEqual(state.level_deliveries, 2)
        self.assertEqual(len(state.gifts), 0)
        self.assertTrue(state.houses[0].served)
        self.assertNotIn("roof_delivery", events2)
        self.assertNotIn("chimney_delivery", events2)

    def test_painted_roof_profile_open_sky_eave_ridge_chimney_and_duplicate(
        self,
    ) -> None:
        """Regression for Finding 3: gifts only score when touching painted surfaces."""
        # 1. Open sky beside pitched cottage eave (local x=4, gift falls to local y=12)
        s1 = _playing_state()
        s1.houses = [G.House(route_x=64.0, y=88.0, variant=0)]
        s1.gifts = [G.Gift(x=67.0, y=97.5, prev_x=67.0, prev_y=97.5)]
        ev_sky = G.step_game(s1, G.Controls())
        self.assertFalse(s1.houses[0].served)
        self.assertEqual(len(s1.gifts), 1)
        self.assertEqual(s1.score, 0)
        self.assertEqual(ev_sky, [])

        # 2. Next tick: gift enters painted snow eave at local y=15 -> roof delivery!
        ev_eave = G.step_game(s1, G.Controls())
        self.assertTrue(s1.houses[0].served)
        self.assertEqual(len(s1.gifts), 0)
        self.assertEqual(s1.score, 100)
        self.assertIn("roof_delivery", ev_eave)

        # 3. Duplicate gift on same served eave -> retired, 0 points, stays lit
        s1.gifts.append(G.Gift(x=65.0, y=102.0, prev_x=65.0, prev_y=102.0))
        ev_dup = G.step_game(s1, G.Controls())
        self.assertEqual(s1.score, 100)
        self.assertEqual(len(s1.gifts), 0)
        self.assertTrue(s1.houses[0].served)
        self.assertNotIn("roof_delivery", ev_dup)

        # 4. Cottage ridge landing (local x=15, touches ridge y=11)
        s2 = _playing_state()
        s2.houses = [G.House(route_x=64.0, y=88.0, variant=0)]
        s2.gifts = [G.Gift(x=78.0, y=94.5, prev_x=78.0, prev_y=94.5)]
        ev_ridge = G.step_game(s2, G.Controls())
        self.assertTrue(s2.houses[0].served)
        self.assertFalse(s2.houses[0].chimney_hit)
        self.assertEqual(s2.score, 100)
        self.assertIn("roof_delivery", ev_ridge)

        # 5. Chimney bonus takes precedence over surrounding roof
        s3 = _playing_state()
        s3.houses = [G.House(route_x=64.0, y=88.0, variant=0)]
        s3.gifts = [G.Gift(x=87.0, y=92.0, prev_x=87.0, prev_y=92.0)]
        ev_chim = G.step_game(s3, G.Controls())
        self.assertTrue(s3.houses[0].served)
        self.assertTrue(s3.houses[0].chimney_hit)
        self.assertEqual(s3.score, 150)
        self.assertIn("chimney_delivery", ev_chim)
        self.assertTrue(any(e.kind == "spark" for e in s3.effects))

        # 6. Townhouse stepped mansard corner: open sky at local x=2..3, y=9 stays clear
        s4 = _playing_state(1)
        s4.houses = [G.House(route_x=64.0, y=80.0, variant=1)]
        # Gift at x=66 (local x=3.2 after scroll=1.2 -> footprint [1.2, 6.2)) at y=85 -> 87.5 (bottom 90.5 => local 10.5)
        # First check local x=2.5 (footprint [0.5, 5.5)) at local y=6.5 -> 9.0 (bottom 12.0 -> wait: test above y=9!)
        s4.gifts = [G.Gift(x=66.0, y=84.5, prev_x=66.0, prev_y=84.5)]
        G.step_game(s4, G.Controls())
        # After 1 tick: house at 62.8, gift at x=66 (local x=3.2, right edge 6.2) -> y=87.0 (bottom 90.0 = local 10.0)
        # At local y=9..10, row 9 starts at x=6 -> footprint [1.2, 6.2) barely clips x=6 on row 9; shift 1px left:
        s5 = _playing_state(1)
        s5.houses = [G.House(route_x=64.0, y=80.0, variant=1)]
        s5.gifts = [G.Gift(x=65.0, y=84.5, prev_x=65.0, prev_y=84.5)]
        G.step_game(s5, G.Controls())
        self.assertFalse(s5.houses[0].served)
        # Next tick enters painted row 11 (x=4..27) and scores
        G.step_game(s5, G.Controls())
        self.assertTrue(s5.houses[0].served)
        self.assertEqual(s5.score, 100)

    def test_roof_collision_rects_align_with_painted_bank1_pixels(self) -> None:
        """Every roof surface rect must correspond to painted pixels in Bank 1."""
        _ensure_pyxel()
        img = pyxel.images[1]
        for prof in L.HOUSE_PROFILES:
            for surf in prof.roof_surfaces:
                for y in range(int(surf.y), int(surf.y + surf.h)):
                    painted = [
                        x
                        for x in range(int(surf.x), int(surf.x + surf.w))
                        if img.pget(prof.u + x, prof.v + y) != 0
                    ]
                    self.assertEqual(
                        len(painted),
                        int(surf.w),
                        f"{prof.name} roof row y={y} has unpainted sky inside {surf}",
                    )

    def test_fast_laser_swept_hit_and_simultaneous_double_hit(self) -> None:
        state = _playing_state()
        state.houses = [G.House(route_x=500.0, y=88.0, variant=0)]
        ufo = G.Ufo(
            x=100.0,
            y=30.0,
            prev_x=100.0,
            prev_y=30.0,
            base_y=30.0,
            speed_x=2.0,
            pattern="straight",
            weave_amp=0.0,
            weave_freq=0.0,
            weave_phase=0.0,
            can_fire=False,
        )
        state.ufos = [ufo]
        state.lasers = [
            G.Laser(x=90.0, y=34.0, prev_x=90.0, prev_y=34.0),
            G.Laser(x=91.0, y=34.0, prev_x=91.0, prev_y=34.0),
        ]
        events = G.step_game(state, G.Controls())
        self.assertEqual(state.score, state.settings.score_ufo)
        self.assertEqual(state.total_ufos, 1)
        self.assertEqual(events.count("ufo_explosion"), 1)
        self.assertEqual(len([e for e in state.effects if e.kind == "ufo"]), 1)

    def test_all_four_lethal_contacts_and_ramming_gives_no_kill_points(self) -> None:
        # 1. UFO hull ramming clears saucer with 0 kill points
        s1 = _playing_state()
        s1.houses = [G.House(route_x=500.0, y=88.0, variant=0)]
        s1.sleigh.x, s1.sleigh.y = 40.0, 30.0
        s1.ufos = [
            G.Ufo(
                x=64.0,
                y=33.0,
                prev_x=64.0,
                prev_y=33.0,
                base_y=33.0,
                speed_x=2.0,
                pattern="straight",
                weave_amp=0.0,
                weave_freq=0.0,
                weave_phase=0.0,
                can_fire=False,
            )
        ]
        ev = G.step_game(s1, G.Controls())
        self.assertEqual(s1.mode, S.MODE_DYING)
        self.assertEqual(s1.lives, 2)
        self.assertEqual(s1.score, 0)
        self.assertEqual(s1.total_ufos, 0)
        self.assertEqual(len(s1.ufos), 0)
        self.assertIn("sleigh_crash", ev)

        # 2. Fast hostile bolt crossing Santa between frames
        s2 = _playing_state()
        s2.houses = [G.House(route_x=500.0, y=88.0, variant=0)]
        s2.sleigh.x, s2.sleigh.y = 40.0, 30.0
        s2.bolts = [G.Bolt(x=72.0, y=38.0, prev_x=72.0, prev_y=38.0, speed_x=40.0)]
        ev = G.step_game(s2, G.Controls())
        self.assertEqual(s2.mode, S.MODE_DYING)
        self.assertEqual(s2.lives, 2)
        self.assertIn("sleigh_crash", ev)

        # 3. Solid roof
        s3 = _playing_state()
        s3.houses = [G.House(route_x=60.0, y=88.0, variant=0)]
        s3.sleigh.x, s3.sleigh.y = 50.0, 92.0
        G.step_game(s3, G.Controls())
        self.assertEqual(s3.mode, S.MODE_DYING)
        self.assertEqual(s3.lives, 2)

        # 4. Chimney collision
        s4 = _playing_state()
        s4.houses = [G.House(route_x=60.0, y=88.0, variant=0)]
        s4.sleigh.x, s4.sleigh.y = 60.0, 86.0
        G.step_game(s4, G.Controls())
        self.assertEqual(s4.mode, S.MODE_DYING)
        self.assertEqual(s4.lives, 2)

    def test_overlapping_lethal_contacts_charge_one_life(self) -> None:
        state = _playing_state()
        state.score = 250
        state.houses = [G.House(route_x=60.0, y=88.0, variant=0)]
        state.sleigh.x, state.sleigh.y = 50.0, 92.0
        state.bolts = [G.Bolt(x=62.0, y=97.0, prev_x=62.0, prev_y=97.0, speed_x=3.0)]
        state.ufos = [
            G.Ufo(
                x=60.0,
                y=95.0,
                prev_x=60.0,
                prev_y=95.0,
                base_y=95.0,
                speed_x=1.0,
                pattern="straight",
                weave_amp=0.0,
                weave_freq=0.0,
                weave_phase=0.0,
                can_fire=False,
            )
        ]
        ev = G.step_game(state, G.Controls())
        self.assertEqual(state.mode, S.MODE_DYING)
        self.assertEqual(state.lives, 2)
        self.assertEqual(state.score, 250)
        self.assertEqual(ev.count("sleigh_crash"), 1)

    def test_respawn_clears_bolts_and_immunity_expires_after_60_ticks(self) -> None:
        state = _playing_state()
        state.houses = [G.House(route_x=900.0, y=88.0, variant=0)]
        state.sleigh.x, state.sleigh.y = 40.0, 30.0
        state.bolts = [
            G.Bolt(x=62.0, y=38.0, prev_x=62.0, prev_y=38.0, speed_x=3.0),
            G.Bolt(x=130.0, y=24.0, prev_x=130.0, prev_y=24.0, speed_x=2.0),
        ]
        G.step_game(state, G.Controls())
        self.assertEqual(state.mode, S.MODE_DYING)
        dist_at_crash = state.distance

        for _ in range(22):
            G.step_game(state, G.Controls())
            self.assertEqual(state.mode, S.MODE_DYING)
            self.assertEqual(state.distance, dist_at_crash)

        G.step_game(state, G.Controls())
        self.assertEqual(state.mode, S.MODE_PLAYING)
        self.assertEqual(state.distance, dist_at_crash)
        self.assertEqual((state.sleigh.x, state.sleigh.y), (S.RESPAWN_X, S.RESPAWN_Y))
        self.assertEqual(state.sleigh.invuln_ticks, 60)
        self.assertEqual(len(state.bolts), 0)

        state.bolts.append(
            G.Bolt(
                x=S.RESPAWN_X + 16,
                y=S.RESPAWN_Y + 8,
                prev_x=S.RESPAWN_X + 16,
                prev_y=S.RESPAWN_Y + 8,
                speed_x=2.0,
            )
        )
        G.step_game(state, G.Controls())
        self.assertEqual(state.mode, S.MODE_PLAYING)
        self.assertEqual(state.lives, 2)
        self.assertEqual(len(state.bolts), 0)
        self.assertEqual(state.sleigh.invuln_ticks, 59)

        for _ in range(59):
            G.step_game(state, G.Controls())
        self.assertEqual(state.sleigh.invuln_ticks, 0)

        state.bolts.append(
            G.Bolt(
                x=state.sleigh.x + 16,
                y=state.sleigh.y + 8,
                prev_x=state.sleigh.x + 16,
                prev_y=state.sleigh.y + 8,
                speed_x=2.0,
            )
        )
        G.step_game(state, G.Controls())
        self.assertEqual(state.mode, S.MODE_DYING)
        self.assertEqual(state.lives, 1)


class UfoFiringRulesTest(unittest.TestCase):
    def test_level1_complete_warning_and_bolt_release(self) -> None:
        state = _playing_state(0)
        state.houses = [G.House(route_x=900.0, y=88.0, variant=0)]
        ufo = G.Ufo(
            x=140.0,
            y=30.0,
            prev_x=140.0,
            prev_y=30.0,
            base_y=30.0,
            speed_x=0.5,
            pattern="straight",
            weave_amp=0.0,
            weave_freq=0.0,
            weave_phase=0.0,
            can_fire=True,
        )
        state.ufos = [ufo]
        ev0 = G.step_game(state, G.Controls())
        self.assertEqual(ufo.fire_phase, "warning")
        self.assertEqual(ufo.fire_timer, 18)
        self.assertIn("ufo_warning", ev0)
        self.assertEqual(len(state.bolts), 0)

        for _ in range(17):
            ev = G.step_game(state, G.Controls())
            self.assertNotIn("ufo_warning", ev)
            self.assertEqual(len(state.bolts), 0)

        G.step_game(state, G.Controls())
        self.assertEqual(len(state.bolts), 1)
        self.assertEqual(state.bolts[0].speed_x, 2.0)
        self.assertEqual(ufo.fire_phase, "cooldown")
        self.assertEqual(ufo.fire_timer, 60)

    def test_laser_cancels_same_tick_ufo_release(self) -> None:
        state = _playing_state(0)
        state.houses = [G.House(route_x=900.0, y=88.0, variant=0)]
        ufo = G.Ufo(
            x=100.0,
            y=30.0,
            prev_x=100.0,
            prev_y=30.0,
            base_y=30.0,
            speed_x=1.0,
            pattern="straight",
            weave_amp=0.0,
            weave_freq=0.0,
            weave_phase=0.0,
            can_fire=True,
            fire_phase="warning",
            fire_timer=1,
            shots_left=1,
        )
        state.ufos = [ufo]
        state.lasers = [G.Laser(x=94.0, y=34.0, prev_x=94.0, prev_y=34.0)]
        ev = G.step_game(state, G.Controls())
        self.assertIn("ufo_explosion", ev)
        self.assertEqual(len(state.bolts), 0)
        self.assertEqual(len(state.ufos), 0)

    def test_level3_double_volley_8_tick_gap(self) -> None:
        state = _playing_state(2)
        state.houses = [G.House(route_x=900.0, y=82.0, variant=2)]
        ufo = G.Ufo(
            x=140.0,
            y=26.0,
            prev_x=140.0,
            prev_y=26.0,
            base_y=26.0,
            speed_x=0.5,
            pattern="straight",
            weave_amp=0.0,
            weave_freq=0.0,
            weave_phase=0.0,
            can_fire=True,
        )
        state.ufos = [ufo]
        G.step_game(state, G.Controls())
        self.assertEqual(ufo.fire_phase, "warning")

        for _ in range(12):
            G.step_game(state, G.Controls())
        self.assertEqual(len(state.bolts), 1)
        self.assertEqual(state.bolts[0].speed_x, 3.0)
        self.assertEqual(ufo.fire_phase, "volley_gap")
        self.assertEqual(ufo.fire_timer, 8)

        for _ in range(7):
            G.step_game(state, G.Controls())
            self.assertEqual(len(state.bolts), 1)
            self.assertEqual(ufo.fire_phase, "volley_gap")

        G.step_game(state, G.Controls())
        self.assertEqual(len(state.bolts), 2)
        self.assertEqual(ufo.fire_phase, "cooldown")
        self.assertEqual(ufo.fire_timer, 45)


class ExplosionAlgorithmTest(unittest.TestCase):
    def test_saucer_fragment_trajectory_and_cel_expiration(self) -> None:
        self.assertIsNone(
            G.fragment_position(80, 40, 4, 0, 5, -4, 0, age=1, launch_age=2)
        )
        self.assertEqual(
            G.fragment_position(80, 40, 4, 0, 5, -4, 0, age=2, launch_age=2),
            (84, 40),
        )
        self.assertEqual(
            G.fragment_position(80, 40, 4, 0, 5, -4, 0, age=6, launch_age=2),
            (89, 36),
        )
        self.assertEqual(G.select_cel(9, G.UFO_EXP_ENDS), 2)
        self.assertIsNone(G.select_cel(10, G.UFO_EXP_ENDS))

    def test_staggered_saucer_bursts_independent_clocks(self) -> None:
        state = _playing_state()
        state.houses = [G.House(route_x=900.0, y=88.0, variant=0)]
        state.effects.append(G.Effect(kind="ufo", cx=80.0, cy=40.0, age=0))
        for _ in range(2):
            G.step_game(state, G.Controls())
        state.ufos = [
            G.Ufo(
                x=110.0,
                y=40.0,
                prev_x=110.0,
                prev_y=40.0,
                base_y=40.0,
                speed_x=1.0,
                pattern="straight",
                weave_amp=0.0,
                weave_freq=0.0,
                weave_phase=0.0,
                can_fire=False,
            )
        ]
        state.lasers = [G.Laser(x=105.0, y=44.0, prev_x=105.0, prev_y=44.0)]
        G.step_game(state, G.Controls())

        ufo_bursts = [e for e in state.effects if e.kind == "ufo"]
        self.assertEqual(len(ufo_bursts), 2)
        self.assertEqual(G.select_cel(ufo_bursts[0].age, G.UFO_EXP_ENDS), 1)
        self.assertEqual(G.select_cel(ufo_bursts[1].age, G.UFO_EXP_ENDS), 0)

    def test_last_life_crash_age_22_and_deterministic_draw(self) -> None:
        _ensure_pyxel()
        state = _playing_state()
        state.lives = 1
        state.level_deliveries = state.current_level().quota
        state.houses = [G.House(route_x=900.0, y=88.0, variant=0)]
        state.bolts = [
            G.Bolt(
                x=state.sleigh.x + 16,
                y=state.sleigh.y + 8,
                prev_x=state.sleigh.x + 16,
                prev_y=state.sleigh.y + 8,
                speed_x=3.0,
            )
        ]
        G.step_game(state, G.Controls())
        self.assertEqual(state.mode, S.MODE_DYING)
        self.assertEqual(state.lives, 0)

        for _ in range(22):
            G.step_game(state, G.Controls())
        self.assertEqual(state.mode, S.MODE_DYING)
        assert state.death_effect is not None
        self.assertEqual(state.death_effect.age, 22)
        self.assertEqual(G.select_cel(state.death_effect.age, G.SLEIGH_DEATH_ENDS), 3)

        R.draw_game(state)
        snap1 = [
            pyxel.pget(x, y)
            for y in range(0, S.SCREEN_H, 4)
            for x in range(0, S.SCREEN_W, 4)
        ]
        R.draw_game(state)
        snap2 = [
            pyxel.pget(x, y)
            for y in range(0, S.SCREEN_H, 4)
            for x in range(0, S.SCREEN_W, 4)
        ]
        self.assertEqual(snap1, snap2)
        self.assertEqual(state.lives, 0)

        ev = G.step_game(state, G.Controls())
        self.assertEqual(state.mode, S.MODE_GAME_OVER)
        self.assertEqual(state.game_over_reason, "out_of_lives")
        self.assertIn("game_over", ev)


class CampaignAndRegressionTest(unittest.TestCase):
    def test_fixed_lane_exploit_cannot_win_campaign(self) -> None:
        """Regression for Finding 1: parking at y=64/66 or any fixed lane loses."""
        for target_y in (64, 66):
            for re_descend in (False, True):
                st = _run_fixed_lane(target_y, re_descend=re_descend, tap_period=15)
                self.assertEqual(
                    st.mode,
                    S.MODE_GAME_OVER,
                    f"Fixed lane y={target_y} (re_descend={re_descend}) should lose",
                )
                self.assertEqual(st.lives, 0)

        for target_y in range(16, 76, 4):
            st = _run_fixed_lane(target_y, re_descend=True, tap_period=15)
            self.assertNotEqual(
                st.mode,
                S.MODE_VICTORY,
                f"Stationary lane y={target_y} should not beat the campaign",
            )

    def test_level1_preserves_clear_first_delivery(self) -> None:
        state = _playing_state(0)
        delivered = False
        for _ in range(220):
            ctrl = G.Controls()
            hx = state.houses[0].route_x - state.distance
            if (
                not state.houses[0].served
                and abs((hx + 16.0) - (state.sleigh.x + 7.0) - 22.0) <= 1.0
            ):
                ctrl.drop = True
            G.step_game(state, ctrl)
            if state.houses[0].served:
                delivered = True
                break
        self.assertTrue(delivered)
        self.assertEqual(state.lives, 3)
        self.assertEqual(len(state.bolts), 0)

    def test_route_finishes_under_continuous_gift_tapping(self) -> None:
        """Regression for Finding 2: tapping Z past last roof cannot stall route end."""
        # 1. Passing quota on Level 1 & Level 3 (Victory) while spamming Z every tick
        for lvl_idx, expected_mode in ((0, S.MODE_LEVEL_CLEAR), (2, S.MODE_VICTORY)):
            state = _playing_state(lvl_idx)
            level = state.current_level()
            state.level_deliveries = level.quota
            last_right = max(
                h.route_x + L.HOUSE_PROFILES[h.variant].max_delivery_x
                for h in state.houses
            )
            state.distance = last_right - 1.0
            # Seed one airborne gift just before the boundary
            state.gifts = [G.Gift(x=50.0, y=50.0, prev_x=50.0, prev_y=50.0)]

            for _ in range(60):
                if state.mode != S.MODE_PLAYING:
                    break
                G.step_game(state, G.Controls(drop=True))

            self.assertTrue(state.spawns_closed)
            self.assertEqual(state.mode, expected_mode)
            self.assertEqual(len(state.gifts), 0)

        # 2. Failing quota while spamming Z every tick still ends with missed_quota
        s_fail = _playing_state(0)
        s_fail.level_deliveries = s_fail.current_level().quota - 1
        last_right = max(
            h.route_x + L.HOUSE_PROFILES[h.variant].max_delivery_x
            for h in s_fail.houses
        )
        s_fail.distance = last_right - 1.0
        for _ in range(60):
            if s_fail.mode != S.MODE_PLAYING:
                break
            G.step_game(s_fail, G.Controls(drop=True))
        self.assertEqual(s_fail.mode, S.MODE_GAME_OVER)
        self.assertEqual(s_fail.game_over_reason, "missed_quota")

        # 3. Last-life crash still takes precedence over quota met while spamming Z
        s_crash = _playing_state(0)
        s_crash.lives = 1
        s_crash.level_deliveries = s_crash.current_level().quota
        last_right = max(
            h.route_x + L.HOUSE_PROFILES[h.variant].max_delivery_x
            for h in s_crash.houses
        )
        s_crash.distance = last_right + 5.0
        s_crash.bolts = [
            G.Bolt(
                x=s_crash.sleigh.x + 16,
                y=s_crash.sleigh.y + 8,
                prev_x=s_crash.sleigh.x + 16,
                prev_y=s_crash.sleigh.y + 8,
                speed_x=2.0,
            )
        ]
        G.step_game(s_crash, G.Controls(drop=True))
        self.assertEqual(s_crash.mode, S.MODE_DYING)
        for _ in range(23):
            G.step_game(s_crash, G.Controls(drop=True))
        self.assertEqual(s_crash.mode, S.MODE_GAME_OVER)
        self.assertEqual(s_crash.game_over_reason, "out_of_lives")

    def test_full_three_level_victory_and_clean_restart(self) -> None:
        state = G.GameState()
        self.assertEqual(state.mode, S.MODE_TITLE)
        G.step_game(state, G.Controls(enter=True))
        self.assertEqual(state.mode, S.MODE_PLAYING)

        for lvl_idx, expected_quota in enumerate((8, 10, 12)):
            level = state.current_level()
            self.assertEqual(level.quota, expected_quota)
            state.level_deliveries = expected_quota
            state.total_deliveries += expected_quota
            state.score += expected_quota * state.settings.score_roof
            last_x = max(h.route_x for h in state.houses)
            state.distance = last_x + L.HOUSE_W + 5.0
            ev = G.step_game(state, G.Controls())
            if lvl_idx < 2:
                self.assertEqual(state.mode, S.MODE_LEVEL_CLEAR)
                self.assertIn("level_clear", ev)
                G.step_game(state, G.Controls(enter=True))
                self.assertEqual(state.mode, S.MODE_PLAYING)
                self.assertEqual(state.level_index, lvl_idx + 1)
                self.assertEqual(state.level_deliveries, 0)
            else:
                self.assertEqual(state.mode, S.MODE_VICTORY)
                self.assertIn("victory", ev)

        self.assertEqual(state.score, (8 + 10 + 12) * state.settings.score_roof)
        self.assertEqual(state.lives, state.settings.start_lives)
        self.assertTrue(state.entering_initials)

        # Confirm initials to save high score, then press Enter to restart
        G.step_game(state, G.Controls(enter=True))
        self.assertFalse(state.entering_initials)
        self.assertEqual(len(state.high_scores), 1)
        G.step_game(state, G.Controls(enter=True))
        self.assertEqual(state.mode, S.MODE_PLAYING)
        self.assertEqual(state.level_index, 0)
        self.assertEqual(state.lives, state.settings.start_lives)
        self.assertEqual(state.score, 0)
        self.assertEqual(state.total_deliveries, 0)
        self.assertEqual(state.total_chimneys, 0)
        self.assertEqual(state.total_ufos, 0)

    def test_surviving_crash_at_route_end_resolves_on_resume(self) -> None:
        state = _playing_state(0)
        state.lives = 2
        state.level_deliveries = 8
        last_x = max(h.route_x for h in state.houses)
        state.distance = last_x + L.HOUSE_W + 5.0
        state.bolts = [
            G.Bolt(
                x=state.sleigh.x + 16,
                y=state.sleigh.y + 8,
                prev_x=state.sleigh.x + 16,
                prev_y=state.sleigh.y + 8,
                speed_x=2.0,
            )
        ]
        G.step_game(state, G.Controls())
        self.assertEqual(state.mode, S.MODE_DYING)
        self.assertEqual(state.lives, 1)

        for _ in range(23):
            G.step_game(state, G.Controls())
        self.assertEqual(state.mode, S.MODE_PLAYING)
        G.step_game(state, G.Controls())
        self.assertEqual(state.mode, S.MODE_LEVEL_CLEAR)
        self.assertEqual(state.lives, 1)


class ClassroomSettingsTest(unittest.TestCase):
    def test_zero_speed_stationary_gift_resolves_quota_pass_and_miss(self) -> None:
        """GIFT_SPEED_Y = 0 with a floating gift cannot stall route completion."""
        zero_cfg = S.Settings(gift_speed_y=0.0)

        # 1. Quota pass (Level 1 -> level_clear, Level 3 -> victory)
        for lvl_idx, expected_mode in ((0, S.MODE_LEVEL_CLEAR), (2, S.MODE_VICTORY)):
            state = _playing_state(lvl_idx, cfg=zero_cfg)
            level = state.current_level()
            state.level_deliveries = level.quota
            last_right = max(
                h.route_x + L.HOUSE_PROFILES[h.variant].max_delivery_x
                for h in state.houses
            )
            # Position just before the final roof leaves and drop a stationary gift over open sky
            state.distance = last_right - 4.0
            state.next_ufo_index = len(level.ufo_spawns)
            state.sleigh.x, state.sleigh.y = 40.0, 22.0
            G.step_game(state, G.Controls(drop=True))
            self.assertEqual(len(state.gifts), 1)
            gift_y0 = state.gifts[0].y

            # Keep tapping drop every tick past the final roof leaving
            ticks = 0
            for _ in range(S.ROUTE_END_MAX_TICKS + 15):
                if state.mode != S.MODE_PLAYING:
                    break
                G.step_game(state, G.Controls(drop=True))
                ticks += 1
                if state.gifts:
                    self.assertEqual(state.gifts[0].y, gift_y0)

            self.assertTrue(state.spawns_closed)
            self.assertEqual(state.mode, expected_mode)
            self.assertEqual(len(state.gifts), 0)
            self.assertLessEqual(ticks, S.ROUTE_END_MAX_TICKS + 6)

        # 2. Missed quota with stationary gift and continued drop input
        s_miss = _playing_state(0, cfg=zero_cfg)
        s_miss.level_deliveries = s_miss.current_level().quota - 1
        last_right = max(
            h.route_x + L.HOUSE_PROFILES[h.variant].max_delivery_x
            for h in s_miss.houses
        )
        s_miss.distance = last_right - 4.0
        s_miss.next_ufo_index = len(s_miss.current_level().ufo_spawns)
        s_miss.sleigh.x, s_miss.sleigh.y = 40.0, 22.0
        G.step_game(s_miss, G.Controls(drop=True))
        self.assertEqual(len(s_miss.gifts), 1)

        for _ in range(S.ROUTE_END_MAX_TICKS + 15):
            if s_miss.mode != S.MODE_PLAYING:
                break
            G.step_game(s_miss, G.Controls(drop=True))

        self.assertEqual(s_miss.mode, S.MODE_GAME_OVER)
        self.assertEqual(s_miss.game_over_reason, "missed_quota")
        self.assertEqual(len(s_miss.gifts), 0)

        # 3. Normal falling gift dropped just before last roof leaves still scores
        s_norm = _playing_state(0)
        s_norm.houses = [G.House(route_x=24.0, y=88.0, variant=0)]
        s_norm.level_deliveries = 7  # One delivery short; final gift wins!
        s_norm.distance = 8.0
        # House is at x=16..48; place gift right above roof at x=30, y=95
        s_norm.gifts = [G.Gift(x=30.0, y=95.0, prev_x=30.0, prev_y=95.0)]
        for _ in range(60):
            if s_norm.mode != S.MODE_PLAYING:
                break
            G.step_game(s_norm, G.Controls())
        self.assertEqual(s_norm.level_deliveries, 8)
        self.assertEqual(s_norm.mode, S.MODE_LEVEL_CLEAR)

    def test_rebound_keys_update_controls_and_bounded_hints(self) -> None:
        # 1. Default bindings
        default_cfg = S.Settings()
        self.assertEqual(
            S.controls_hint_lines(default_cfg),
            ("FLY: ARROWS", "GIFT:Z  LASER:X  PAUSE:P"),
        )

        # 2. WASD + custom actions + custom tuning
        custom = S.Settings(
            key_left=pyxel.KEY_A,
            key_right=pyxel.KEY_D,
            key_up=pyxel.KEY_W,
            key_down=pyxel.KEY_S,
            key_drop=pyxel.KEY_SPACE,
            key_fire=pyxel.KEY_F,
            key_pause=pyxel.KEY_TAB,
            key_start=pyxel.KEY_E,
            score_roof=125,
            gift_speed_y=3.5,
            level_quotas=(4, 5, 6),
        )
        self.assertEqual(
            S.controls_hint_lines(custom),
            ("FLY: WASD", "GIFT:SPACE  LASER:F  PAUSE:TAB"),
        )
        self.assertEqual(S.start_prompt_text(custom, "TO START"), "PRESS E TO START")
        self.assertEqual(S.start_prompt_text(custom, "CONTINUE"), "E: CONTINUE")
        self.assertEqual(S.pause_resume_text(custom), "PRESS TAB TO RESUME")

        # 3. Mixed example: Up=W, others arrows, Drop=Space, Fire=Left Shift
        mixed = S.Settings(
            key_up=pyxel.KEY_W,
            key_drop=pyxel.KEY_SPACE,
            key_fire=pyxel.KEY_LSHIFT,
        )
        move_line, action_line = S.controls_hint_lines(mixed)
        self.assertEqual(move_line, "FLY U:W D:DOWN L:LEFT R:RIGHT")
        self.assertEqual(action_line, "GIFT:SPACE  LASER:LSHIFT  PAUSE:P")
        for line in (move_line, action_line, S.start_prompt_text(mixed, "TO START")):
            self.assertLessEqual(len(line), S.TITLE_HINT_MAX_CHARS)
            self.assertLessEqual(len(line) * 4, 144)

        # 4. Extreme all-long bindings stay cleanly within panel width
        extreme = S.Settings(
            key_up=pyxel.KEY_LSHIFT,
            key_down=pyxel.KEY_RSHIFT,
            key_left=pyxel.KEY_LCTRL,
            key_right=pyxel.KEY_RCTRL,
            key_drop=pyxel.KEY_BACKSPACE,
            key_fire=pyxel.KEY_CAPSLOCK,
            key_pause=pyxel.KEY_LSHIFT,
            key_start=pyxel.KEY_LSHIFT,
        )
        for line in (
            *S.controls_hint_lines(extreme),
            S.start_prompt_text(extreme, "TO START"),
        ):
            self.assertLessEqual(len(line), S.TITLE_HINT_MAX_CHARS)
            self.assertLessEqual(len(line) * 4, 144)

        # Verify read_controls honors custom key bindings
        pressed_held = {pyxel.KEY_D, pyxel.KEY_W}
        pressed_edge = {pyxel.KEY_SPACE, pyxel.KEY_F, pyxel.KEY_TAB, pyxel.KEY_E}
        with (
            patch.object(pyxel, "btn", side_effect=lambda k: k in pressed_held),
            patch.object(pyxel, "btnp", side_effect=lambda k: k in pressed_edge),
        ):
            ctrl = M.read_controls(custom)
        self.assertTrue(ctrl.right)
        self.assertTrue(ctrl.up)
        self.assertFalse(ctrl.left)
        self.assertTrue(ctrl.drop)
        self.assertTrue(ctrl.fire)
        self.assertTrue(ctrl.pause)
        self.assertTrue(ctrl.enter)

        # Verify custom tuning flows into live simulation & level quotas
        st = _playing_state(0, cfg=custom)
        self.assertEqual(st.current_level().quota, 4)
        st.houses = [G.House(route_x=64.0, y=88.0, variant=0)]
        st.gifts = [G.Gift(x=78.0, y=94.5, prev_x=78.0, prev_y=94.5)]
        G.step_game(st, G.Controls())
        self.assertEqual(st.score, 125)


class PauseHighScoreAndAuditFixesTest(unittest.TestCase):
    def test_pause_freezes_playing_and_dying_and_resumes_cleanly(self) -> None:
        state = _playing_state(0)
        state.sleigh.invuln_ticks = 30
        G.step_game(state, G.Controls(right=True, drop=True))
        snap = (
            state.tick,
            state.distance,
            state.sleigh.x,
            state.sleigh.y,
            state.sleigh.invuln_ticks,
            state.gifts[0].y,
        )

        # Pause freezes everything and emits pause_music
        ev_pause = G.step_game(state, G.Controls(pause=True))
        self.assertEqual(state.mode, S.MODE_PAUSED)
        self.assertEqual(ev_pause, ["pause_music"])

        # Inputs during pause do not advance tick, movement, drops, or timers
        for _ in range(10):
            ev = G.step_game(
                state, G.Controls(right=True, down=True, drop=True, fire=True)
            )
            self.assertEqual(ev, [])
            self.assertEqual(state.mode, S.MODE_PAUSED)
        self.assertEqual(
            (
                state.tick,
                state.distance,
                state.sleigh.x,
                state.sleigh.y,
                state.sleigh.invuln_ticks,
                state.gifts[0].y,
            ),
            snap,
        )

        # Resume restores MODE_PLAYING and emits resume_music
        ev_res = G.step_game(state, G.Controls(pause=True))
        self.assertEqual(state.mode, S.MODE_PLAYING)
        self.assertEqual(ev_res, ["resume_music"])

        # Pausing during MODE_DYING freezes death explosion clock and resumes dying
        state.sleigh.invuln_ticks = 0
        state.bolts.append(
            G.Bolt(
                x=state.sleigh.x + 16,
                y=state.sleigh.y + 8,
                prev_x=state.sleigh.x + 16,
                prev_y=state.sleigh.y + 8,
                speed_x=2.0,
            )
        )
        G.step_game(state, G.Controls())
        self.assertEqual(state.mode, S.MODE_DYING)
        assert state.death_effect is not None
        age0 = state.death_effect.age
        G.step_game(state, G.Controls(pause=True))
        self.assertEqual(state.mode, S.MODE_PAUSED)
        for _ in range(5):
            G.step_game(state, G.Controls())
        self.assertEqual(state.death_effect.age, age0)
        G.step_game(state, G.Controls(enter=True))
        self.assertEqual(state.mode, S.MODE_DYING)

    def test_respawn_avoids_ufo_and_never_goes_solid_inside_ufo(self) -> None:
        # 1. Respawn chooses a clear altitude when a UFO sits at (RESPAWN_X, RESPAWN_Y)
        s1 = _playing_state(0)
        s1.houses = [G.House(route_x=900.0, y=88.0, variant=0)]
        s1.ufos = [
            G.Ufo(
                x=S.RESPAWN_X + 6.0,
                y=S.RESPAWN_Y + 2.0,
                prev_x=S.RESPAWN_X + 6.0,
                prev_y=S.RESPAWN_Y + 2.0,
                base_y=S.RESPAWN_Y + 2.0,
                speed_x=0.0,
                pattern="straight",
                weave_amp=0.0,
                weave_freq=0.0,
                weave_phase=0.0,
                can_fire=False,
            )
        ]
        s1.lives = 2
        s1.mode = S.MODE_DYING
        s1.death_effect = G.Effect(kind="sleigh", cx=40.0, cy=40.0, age=22)
        s1.effects = [s1.death_effect]
        G.step_game(s1, G.Controls())
        self.assertEqual(s1.mode, S.MODE_PLAYING)
        self.assertNotEqual(s1.sleigh.y, S.RESPAWN_Y)
        self.assertFalse(G._sleigh_overlaps_solid_hazard(s1))

        # 2. Invulnerability holds at 1 while Santa overlaps a UFO, then expires once clear
        s2 = _playing_state(0)
        s2.houses = [G.House(route_x=900.0, y=88.0, variant=0)]
        s2.sleigh.x, s2.sleigh.y = 40.0, 30.0
        s2.sleigh.invuln_ticks = 2
        ufo = G.Ufo(
            x=48.0,
            y=34.0,
            prev_x=48.0,
            prev_y=34.0,
            base_y=34.0,
            speed_x=4.0,
            pattern="straight",
            weave_amp=0.0,
            weave_freq=0.0,
            weave_phase=0.0,
            can_fire=False,
        )
        s2.ufos = [ufo]
        # Tick 1: invuln 2 -> 1 while overlapping UFO (survives)
        G.step_game(s2, G.Controls())
        self.assertEqual(s2.mode, S.MODE_PLAYING)
        self.assertEqual(s2.lives, 3)
        self.assertEqual(s2.sleigh.invuln_ticks, 1)

        # Tick 2..5: UFO still overlapping Santa's hull -> invuln holds at 1, NO death!
        G.step_game(s2, G.Controls())
        self.assertEqual(s2.mode, S.MODE_PLAYING)
        self.assertEqual(s2.lives, 3)
        self.assertEqual(s2.sleigh.invuln_ticks, 1)

        # Advance until UFO passes completely off Santa's left side
        for _ in range(12):
            G.step_game(s2, G.Controls())
            self.assertEqual(s2.mode, S.MODE_PLAYING)
            self.assertEqual(s2.lives, 3)
        # Once clear of the UFO, invulnerability cleanly drops to 0
        self.assertEqual(s2.sleigh.invuln_ticks, 0)

    def test_high_score_initials_entry_ranking_and_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            score_path = Path(tmp) / "highscores.json"
            store = H.FileHighScoreStore(score_path)
            state = G.GameState(high_score_store=store)
            G.start_new_campaign(state)
            state.score = 1450
            state.lives = 1
            state.bolts = [
                G.Bolt(
                    x=state.sleigh.x + 16,
                    y=state.sleigh.y + 8,
                    prev_x=state.sleigh.x + 16,
                    prev_y=state.sleigh.y + 8,
                    speed_x=2.0,
                )
            ]
            # Die on last life -> Game Over enters initials entry because score > 0
            G.step_game(state, G.Controls())
            for _ in range(23):
                G.step_game(state, G.Controls())
            self.assertEqual(state.mode, S.MODE_GAME_OVER)
            self.assertTrue(state.entering_initials)

            # Type "A", "N", cycle third letter with up_press ("B"), backspace, type "D", then save
            G.step_game(state, G.Controls(typed_char="A"))
            G.step_game(state, G.Controls(typed_char="N"))
            G.step_game(state, G.Controls(up_press=True))
            self.assertEqual("".join(state.initials_chars), "ANB")
            G.step_game(state, G.Controls(typed_char="D"))
            self.assertEqual("".join(state.initials_chars), "AND")
            ev = G.step_game(state, G.Controls(enter=True))
            self.assertIn("high_score_saved", ev)
            self.assertFalse(state.entering_initials)
            self.assertEqual(state.last_high_score_rank, 0)
            self.assertEqual(state.high_scores[0].initials, "AND")
            self.assertEqual(state.high_scores[0].score, 1450)

            # Fresh GameState loads persisted high scores from disk
            reloaded = G.GameState(high_score_store=H.FileHighScoreStore(score_path))
            self.assertEqual(len(reloaded.high_scores), 1)
            self.assertEqual(reloaded.high_scores[0].initials, "AND")
            self.assertEqual(reloaded.high_scores[0].score, 1450)

            # Title screen H key toggles high-score board overlay
            G.step_game(reloaded, G.Controls(scores=True))
            self.assertTrue(reloaded.show_title_scores)
            G.step_game(reloaded, G.Controls(scores=True))
            self.assertFalse(reloaded.show_title_scores)

        # BrowserHighScoreStore persists cleanly against a localStorage-like dict
        class FakeStorage:
            def __init__(self) -> None:
                self.data: dict[str, str] = {}

            def getItem(self, k: str) -> str | None:
                return self.data.get(k)

            def setItem(self, k: str, v: str) -> None:
                self.data[k] = v

        bstore = H.BrowserHighScoreStore(FakeStorage())
        entries, rank = H.insert_high_score([], "XYZ", 3200, 3, True)
        self.assertEqual(rank, 0)
        bstore.save(entries)
        loaded = bstore.load()
        self.assertEqual(len(loaded), 1)
        self.assertEqual(
            (loaded[0].initials, loaded[0].score, loaded[0].won), ("XYZ", 3200, True)
        )

    def test_denied_browser_storage_property_uses_session_scores(self) -> None:
        window = Mock()
        with (
            patch.object(
                type(window), "localStorage", new_callable=PropertyMock, create=True
            ) as storage,
            patch.dict(sys.modules, {"js": Mock(window=window)}),
        ):
            storage.side_effect = RuntimeError("SecurityError")
            store = H.create_default_store()
        self.assertIsInstance(store, H.MemoryHighScoreStore)
        entries = [H.HighScoreEntry("ACE", 250)]
        store.save(entries)
        self.assertEqual(store.load(), entries)

    def test_denied_browser_reads_and_writes_keep_session_scores(self) -> None:
        entries = [H.HighScoreEntry("ACE", 250)]
        for method in ("getItem", "setItem"):
            with self.subTest(method=method):
                storage = Mock()
                storage.getItem.return_value = None
                getattr(storage, method).side_effect = RuntimeError(
                    "Storage unavailable"
                )
                store = H.BrowserHighScoreStore(storage)
                self.assertEqual(store.load(), [])
                store.save(entries)
                self.assertEqual(store.load(), entries)

    def test_invalid_utf8_score_file_recovers_on_next_save(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "highscores.json"
            path.write_bytes(bytes([255]))
            store = H.FileHighScoreStore(path)
            self.assertEqual(store.load(), [])
            entries = [H.HighScoreEntry("ACE", 250)]
            store.save(entries)
            self.assertEqual(H.FileHighScoreStore(path).load(), entries)

    def test_deliveries_never_exceed_houses_and_oversized_quotas_clamp(self) -> None:
        cfg = S.Settings(level_quotas=(99, 99, 99))
        lvls = L.build_levels(cfg)
        self.assertEqual([lvl.quota for lvl in lvls], [12, 15, 18])

        # Multiple simultaneous gifts hitting the same unserved house count once
        state = _playing_state(0)
        state.houses = [G.House(route_x=64.0, y=88.0, variant=0)]
        state.gifts = [
            G.Gift(x=78.0, y=94.5, prev_x=78.0, prev_y=94.5),
            G.Gift(x=79.0, y=94.5, prev_x=79.0, prev_y=94.5),
            G.Gift(x=87.0, y=92.0, prev_x=87.0, prev_y=92.0),
        ]
        G.step_game(state, G.Controls())
        self.assertEqual(state.level_deliveries, 1)
        self.assertLessEqual(state.level_deliveries, len(state.houses))

    def test_offscreen_charging_ufo_does_not_fire_invisible_bolt(self) -> None:
        state = _playing_state(0)
        state.houses = [G.House(route_x=900.0, y=88.0, variant=0)]
        ufo = G.Ufo(
            x=-G.SAUCER_W - 1.0,
            y=30.0,
            prev_x=-G.SAUCER_W,
            prev_y=30.0,
            base_y=30.0,
            speed_x=1.0,
            pattern="straight",
            weave_amp=0.0,
            weave_freq=0.0,
            weave_phase=0.0,
            can_fire=True,
            fire_phase="warning",
            fire_timer=1,
            shots_left=1,
        )
        state.ufos = [ufo]
        G.step_game(state, G.Controls())
        self.assertEqual(len(state.bolts), 0)


if __name__ == "__main__":
    unittest.main()
