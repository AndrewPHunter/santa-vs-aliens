"""Comprehensive unit and campaign tests for Santa vs Aliens game rules."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

import pyxel

ROOT = Path(__file__).resolve().parents[2]
GAME_PATH = ROOT / "src/santa-vs-aliens/main.py"


def _load_game_module():
    spec = importlib.util.spec_from_file_location("santa_vs_aliens_main", GAME_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


G = _load_game_module()


def _playing_state(level_index: int = 0) -> G.GameState:
    state = G.GameState()
    G.start_new_campaign(state)
    if level_index != 0:
        G.load_level(state, level_index)
    return state


class GameplayRulesTest(unittest.TestCase):
    def test_simultaneous_steering_drop_and_fire(self) -> None:
        state = _playing_state()
        x0, y0 = state.sleigh.x, state.sleigh.y
        events = G.step_game(
            state,
            G.Controls(right=True, down=True, drop=True, fire=True),
        )
        self.assertEqual(state.sleigh.x, x0 + G.PLAYER_SPEED_X)
        self.assertEqual(state.sleigh.y, y0 + G.PLAYER_SPEED_Y)
        self.assertEqual(len(state.gifts), 1)
        self.assertEqual(len(state.lasers), 1)
        self.assertIn("gift_drop", events)
        self.assertIn("laser_fire", events)

        # Moving Santa afterward does not move the dropped gift horizontally
        gx = state.gifts[0].x
        G.step_game(state, G.Controls(left=True))
        self.assertEqual(state.gifts[0].x, gx)

    def test_300_point_scoring_example_and_duplicate_delivery(self) -> None:
        """1 roof (100) + 1 chimney (150) + 2 UFO laser kills (50) = 300, 2 houses served."""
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
        # Place gift 1 over cottage 0 roof (x=68, away from chimney x=81..87)
        # Place gift 2 directly over cottage 1 chimney opening (x=110+24=134)
        # Place two lasers directly hitting the two UFOs
        state.gifts = [
            G.Gift(x=68.0, y=98.0, prev_x=68.0, prev_y=98.0),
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
        state.gifts.append(G.Gift(x=67.0, y=98.0, prev_x=67.0, prev_y=98.0))
        events2 = G.step_game(state, G.Controls())
        self.assertEqual(state.score, 300)
        self.assertEqual(state.level_deliveries, 2)
        self.assertEqual(len(state.gifts), 0)
        self.assertTrue(state.houses[0].served)
        self.assertNotIn("roof_delivery", events2)
        self.assertNotIn("chimney_delivery", events2)

    def test_chimney_precedence_over_roof(self) -> None:
        state = _playing_state()
        # Chimney opening overlaps/sits right above roof edge at x=21..27
        state.houses = [G.House(route_x=60.0, y=88.0, variant=0)]
        # Gift falls right through chimney mouth and into roof in one tick
        state.gifts = [G.Gift(x=83.0, y=94.5, prev_x=83.0, prev_y=94.5)]
        events = G.step_game(state, G.Controls())
        self.assertEqual(state.score, G.SCORE_CHIMNEY)
        self.assertEqual(state.total_chimneys, 1)
        self.assertIn("chimney_delivery", events)
        self.assertTrue(any(e.kind == "spark" for e in state.effects))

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
        # Two lasers both crossing the UFO on the exact same tick
        state.lasers = [
            G.Laser(x=90.0, y=34.0, prev_x=90.0, prev_y=34.0),
            G.Laser(x=91.0, y=34.0, prev_x=91.0, prev_y=34.0),
        ]
        events = G.step_game(state, G.Controls())
        self.assertEqual(state.score, G.SCORE_UFO)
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
        self.assertEqual(s1.mode, G.MODE_DYING)
        self.assertEqual(s1.lives, 2)
        self.assertEqual(s1.score, 0)
        self.assertEqual(s1.total_ufos, 0)
        self.assertEqual(len(s1.ufos), 0)
        self.assertIn("sleigh_crash", ev)

        # 2. Fast hostile bolt crossing Santa between frames
        s2 = _playing_state()
        s2.houses = [G.House(route_x=500.0, y=88.0, variant=0)]
        s2.sleigh.x, s2.sleigh.y = 40.0, 30.0
        # Bolt jumps across sleigh hull in one fast tick (speed=40)
        s2.bolts = [G.Bolt(x=72.0, y=38.0, prev_x=72.0, prev_y=38.0, speed_x=40.0)]
        ev = G.step_game(s2, G.Controls())
        self.assertEqual(s2.mode, G.MODE_DYING)
        self.assertEqual(s2.lives, 2)
        self.assertIn("sleigh_crash", ev)

        # 3. Solid roof
        s3 = _playing_state()
        s3.houses = [G.House(route_x=60.0, y=88.0, variant=0)]
        s3.sleigh.x, s3.sleigh.y = 50.0, 92.0
        G.step_game(s3, G.Controls())
        self.assertEqual(s3.mode, G.MODE_DYING)
        self.assertEqual(s3.lives, 2)

        # 4. Chimney collision
        s4 = _playing_state()
        s4.houses = [G.House(route_x=60.0, y=88.0, variant=0)]
        # Cottage chimney solid at x=60+21=81..88, y=88+8=96..104
        s4.sleigh.x, s4.sleigh.y = 60.0, 86.0
        G.step_game(s4, G.Controls())
        self.assertEqual(s4.mode, G.MODE_DYING)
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
        self.assertEqual(state.mode, G.MODE_DYING)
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
        self.assertEqual(state.mode, G.MODE_DYING)
        dist_at_crash = state.distance

        # Route stays frozen during 22 dying ticks
        for _ in range(22):
            G.step_game(state, G.Controls())
            self.assertEqual(state.mode, G.MODE_DYING)
            self.assertEqual(state.distance, dist_at_crash)

        # 23rd tick finishes explosion and respawns Santa high-left with 60 protected ticks
        G.step_game(state, G.Controls())
        self.assertEqual(state.mode, G.MODE_PLAYING)
        self.assertEqual(state.distance, dist_at_crash)
        self.assertEqual((state.sleigh.x, state.sleigh.y), (G.RESPAWN_X, G.RESPAWN_Y))
        self.assertEqual(state.sleigh.invuln_ticks, 60)
        self.assertEqual(len(state.bolts), 0)

        # A bolt touching Santa during protection is consumed harmlessly
        state.bolts.append(
            G.Bolt(
                x=G.RESPAWN_X + 16,
                y=G.RESPAWN_Y + 8,
                prev_x=G.RESPAWN_X + 16,
                prev_y=G.RESPAWN_Y + 8,
                speed_x=2.0,
            )
        )
        G.step_game(state, G.Controls())
        self.assertEqual(state.mode, G.MODE_PLAYING)
        self.assertEqual(state.lives, 2)
        self.assertEqual(len(state.bolts), 0)
        self.assertEqual(state.sleigh.invuln_ticks, 59)

        # Finish remaining 59 protected ticks
        for _ in range(59):
            G.step_game(state, G.Controls())
        self.assertEqual(state.sleigh.invuln_ticks, 0)

        # Next tick is unprotected: bolt kills Santa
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
        self.assertEqual(state.mode, G.MODE_DYING)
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

        # 18th tick after warning starts releases 1 bolt at 2 px/tick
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
        # Laser kills UFO on the exact tick fire_timer would hit 0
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
        # Tick 0: enters warning (12 ticks)
        G.step_game(state, G.Controls())
        self.assertEqual(ufo.fire_phase, "warning")

        # 12 ticks later -> first bolt fires, enters volley_gap (8 ticks)
        for _ in range(12):
            G.step_game(state, G.Controls())
        self.assertEqual(len(state.bolts), 1)
        self.assertEqual(state.bolts[0].speed_x, 3.0)
        self.assertEqual(ufo.fire_phase, "volley_gap")
        self.assertEqual(ufo.fire_timer, 8)

        # Next 7 ticks: still 1 bolt, rim remains lit ("volley_gap")
        for _ in range(7):
            G.step_game(state, G.Controls())
            self.assertEqual(len(state.bolts), 1)
            self.assertEqual(ufo.fire_phase, "volley_gap")

        # 8th tick after first bolt: second bolt fires, enters cooldown (45)
        G.step_game(state, G.Controls())
        self.assertEqual(len(state.bolts), 2)
        self.assertEqual(ufo.fire_phase, "cooldown")
        self.assertEqual(ufo.fire_timer, 45)


class ExplosionAlgorithmTest(unittest.TestCase):
    def test_saucer_fragment_trajectory_and_cel_expiration(self) -> None:
        # From docs/architecture/explosions.md acceptance checks:
        # Centered at (80, 40), right rim (+4, 0, +5, -4, g=0):
        # age 2 -> (84, 40), age 6 -> (89, 36). Age 9 -> cel 2. Age 10 -> None.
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
        # Advance 3 ticks, spawning second burst on tick 3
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
        if getattr(pyxel, "width", 0) == 0:
            pyxel.init(G.SCREEN_W, G.SCREEN_H, headless=True)
        pyxel.load(str(ROOT / "src/santa-vs-aliens/my_resource.pyxres"))

        state = _playing_state()
        state.lives = 1
        state.level_deliveries = state.current_level().quota  # Quota already met!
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
        self.assertEqual(state.mode, G.MODE_DYING)
        self.assertEqual(state.lives, 0)

        for _ in range(22):
            G.step_game(state, G.Controls())
        self.assertEqual(state.mode, G.MODE_DYING)
        assert state.death_effect is not None
        self.assertEqual(state.death_effect.age, 22)
        self.assertEqual(G.select_cel(state.death_effect.age, G.SLEIGH_DEATH_ENDS), 3)

        # Repeated draw calls produce identical screen pixels and never mutate state
        G.draw_game(state)
        snap1 = [
            pyxel.pget(x, y)
            for y in range(0, G.SCREEN_H, 4)
            for x in range(0, G.SCREEN_W, 4)
        ]
        G.draw_game(state)
        snap2 = [
            pyxel.pget(x, y)
            for y in range(0, G.SCREEN_H, 4)
            for x in range(0, G.SCREEN_W, 4)
        ]
        self.assertEqual(snap1, snap2)
        self.assertEqual(state.lives, 0)

        # Next tick enters game over even though quota was met
        ev = G.step_game(state, G.Controls())
        self.assertEqual(state.mode, G.MODE_GAME_OVER)
        self.assertEqual(state.game_over_reason, "out_of_lives")
        self.assertIn("game_over", ev)


class CampaignFlowTest(unittest.TestCase):
    def test_full_three_level_victory_and_clean_restart(self) -> None:
        state = G.GameState()
        self.assertEqual(state.mode, G.MODE_TITLE)
        G.step_game(state, G.Controls(enter=True))
        self.assertEqual(state.mode, G.MODE_PLAYING)
        self.assertEqual(state.level_index, 0)

        for lvl_idx, expected_quota in enumerate((8, 10, 12)):
            level = state.current_level()
            self.assertEqual(level.quota, expected_quota)
            # Deliver exactly quota via houses, then advance past route end
            state.level_deliveries = expected_quota
            state.total_deliveries += expected_quota
            state.score += expected_quota * G.SCORE_ROOF
            last_x = max(h.route_x for h in state.houses)
            state.distance = last_x + G.HOUSE_W + 5.0
            ev = G.step_game(state, G.Controls())
            if lvl_idx < 2:
                self.assertEqual(state.mode, G.MODE_LEVEL_CLEAR)
                self.assertIn("level_clear", ev)
                G.step_game(state, G.Controls(enter=True))
                self.assertEqual(state.mode, G.MODE_PLAYING)
                self.assertEqual(state.level_index, lvl_idx + 1)
                self.assertEqual(state.level_deliveries, 0)
            else:
                self.assertEqual(state.mode, G.MODE_VICTORY)
                self.assertIn("victory", ev)

        self.assertEqual(state.score, (8 + 10 + 12) * G.SCORE_ROOF)
        self.assertEqual(state.lives, G.START_LIVES)

        # Restart resets back to Tinsel Lane with 3 lives and zero counters
        G.step_game(state, G.Controls(enter=True))
        self.assertEqual(state.mode, G.MODE_PLAYING)
        self.assertEqual(state.level_index, 0)
        self.assertEqual(state.lives, G.START_LIVES)
        self.assertEqual(state.score, 0)
        self.assertEqual(state.total_deliveries, 0)
        self.assertEqual(state.total_chimneys, 0)
        self.assertEqual(state.total_ufos, 0)

    def test_missed_quota_by_one_and_final_airborne_gift(self) -> None:
        # 1. One below quota ends with missed_quota
        s1 = _playing_state(0)
        s1.level_deliveries = 7
        last_x = max(h.route_x for h in s1.houses)
        s1.distance = last_x + G.HOUSE_W + 5.0
        ev = G.step_game(s1, G.Controls())
        self.assertEqual(s1.mode, G.MODE_GAME_OVER)
        self.assertEqual(s1.game_over_reason, "missed_quota")
        self.assertEqual((s1.missed_actual, s1.missed_required), (7, 8))
        self.assertIn("game_over", ev)

        # 2. Airborne gift delays level end until it resolves
        s2 = _playing_state(0)
        s2.level_deliveries = 8
        last_x = max(h.route_x for h in s2.houses)
        s2.distance = last_x + G.HOUSE_W + 5.0
        s2.gifts = [G.Gift(x=50.0, y=100.0, prev_x=50.0, prev_y=100.0)]
        G.step_game(s2, G.Controls())
        self.assertEqual(s2.mode, G.MODE_PLAYING)
        self.assertTrue(s2.spawns_closed)
        # Step until gift leaves bottom of screen
        for _ in range(20):
            if s2.mode != G.MODE_PLAYING:
                break
            G.step_game(s2, G.Controls())
        self.assertEqual(s2.mode, G.MODE_LEVEL_CLEAR)

    def test_surviving_crash_at_route_end_resolves_on_resume(self) -> None:
        state = _playing_state(0)
        state.lives = 2
        state.level_deliveries = 8
        last_x = max(h.route_x for h in state.houses)
        state.distance = last_x + G.HOUSE_W + 5.0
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
        self.assertEqual(state.mode, G.MODE_DYING)
        self.assertEqual(state.lives, 1)

        for _ in range(23):
            G.step_game(state, G.Controls())
        # Respawned on tick 23 into playing
        self.assertEqual(state.mode, G.MODE_PLAYING)
        # Next tick resolves level clear with preserved remaining life
        G.step_game(state, G.Controls())
        self.assertEqual(state.mode, G.MODE_LEVEL_CLEAR)
        self.assertEqual(state.lives, 1)


if __name__ == "__main__":
    unittest.main()
