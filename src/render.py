"""Pure deterministic Pyxel renderer for Santa vs Aliens."""

from __future__ import annotations

import math

import pyxel

from game import (
    SANTA_H,
    SANTA_W,
    SAUCER_H,
    SAUCER_W,
    SLEIGH_DEATH_ENDS,
    SLEIGH_FRAGMENTS,
    SPARK_ENDS,
    UFO_EXP_ENDS,
    UFO_FRAGMENTS,
    GameState,
    fragment_position,
    select_cel,
)
from levels import HOUSE_H, HOUSE_PROFILES, HOUSE_W
from settings import (
    CHARGE_CEL_PERIOD,
    HUD_H,
    LASER_W,
    MODE_DYING,
    MODE_LEVEL_CLEAR,
    MODE_PAUSED,
    MODE_PLAYING,
    MODE_TITLE,
    MODE_VICTORY,
    SCREEN_H,
    SCREEN_W,
    controls_hint_lines,
    pause_resume_text,
    start_prompt_text,
)

# Sprite sheet regions in Bank 0 (docs/art-direction.md)
SPR_UFO_EXP = (0, 0, 32, 16, 16)
SPR_SPARK = (0, 0, 48, 8, 8)
SPR_SLEIGH_DEATH = (0, 0, 56, 32, 24)

STARS = (
    (12, 16, 7),
    (28, 24, 6),
    (45, 14, 12),
    (63, 21, 7),
    (81, 15, 6),
    (99, 25, 12),
    (118, 17, 7),
    (138, 22, 6),
    (151, 14, 7),
    (19, 38, 12),
    (52, 34, 6),
    (74, 42, 12),
    (108, 36, 7),
    (132, 41, 12),
    (146, 33, 6),
    (36, 48, 12),
    (91, 50, 6),
    (124, 49, 12),
)


def _draw_sky_and_scenery(theme: str, scroll: float, tick: int) -> None:
    pyxel.cls(1)

    for idx, (sx, sy, col) in enumerate(STARS):
        px = int((sx - scroll * 0.08) % SCREEN_W)
        if (tick // 12 + idx) % 5 == 0:
            pyxel.pset(px, sy, 12 if col == 7 else 5)
        else:
            pyxel.pset(px, sy, col)

    moon_x = 144 if theme != "tower" else 20
    moon_y = 20
    pyxel.circ(moon_x, moon_y, 6, 7)
    pyxel.circ(moon_x + 2, moon_y - 1, 5, 1)

    if theme == "cottage":
        far = int(scroll * 0.2) % 80
        for base in range(-far, SCREEN_W + 80, 80):
            pyxel.elli(base - 10, 88, 56, 36, 5)
            pyxel.elli(base + 30, 92, 60, 34, 5)
            pyxel.tri(base + 14, 76, base + 9, 92, base + 19, 92, 5)
            pyxel.tri(base + 24, 80, base + 20, 93, base + 28, 93, 5)
            pyxel.rect(base + 50, 86, 12, 12, 5)
            pyxel.tri(base + 48, 86, base + 56, 80, base + 64, 86, 5)
            pyxel.line(base + 49, 85, base + 56, 80, 12)
            pyxel.line(base + 56, 80, base + 63, 85, 12)
            pyxel.pset(base + 55, 90, 9)
    elif theme == "townhouse":
        far = int(scroll * 0.25) % 96
        for base in range(-far, SCREEN_W + 96, 96):
            pyxel.rect(base + 4, 68, 22, 46, 5)
            pyxel.rect(base + 28, 60, 20, 54, 5)
            pyxel.rect(base + 52, 72, 26, 42, 5)
            pyxel.rect(base + 80, 64, 14, 50, 5)
            pyxel.line(base + 4, 68, base + 25, 68, 12)
            pyxel.line(base + 28, 60, base + 47, 60, 12)
            pyxel.line(base + 52, 72, base + 77, 72, 12)
            pyxel.line(base + 80, 64, base + 93, 64, 12)
            wt_x = base + 33
            pyxel.line(wt_x + 2, 60, wt_x + 3, 54, 5)
            pyxel.line(wt_x + 8, 60, wt_x + 7, 54, 5)
            pyxel.line(wt_x + 2, 57, wt_x + 8, 57, 12)
            pyxel.rect(wt_x, 47, 11, 7, 5)
            pyxel.line(wt_x, 50, wt_x + 10, 50, 1)
            pyxel.tri(wt_x - 1, 47, wt_x + 5, 42, wt_x + 11, 47, 5)
            pyxel.line(wt_x, 46, wt_x + 5, 42, 12)
            pyxel.line(wt_x + 5, 42, wt_x + 10, 46, 12)
            pyxel.pset(base + 10, 74, 9)
            pyxel.pset(base + 18, 78, 1)
            pyxel.pset(base + 36, 68, 9)
            pyxel.pset(base + 62, 78, 9)
            pyxel.pset(base + 85, 72, 1)
    else:
        far = int(scroll * 0.22) % 96
        for base in range(-far, SCREEN_W + 96, 96):
            pyxel.rect(base + 2, 58, 18, 56, 5)
            pyxel.rect(base + 24, 50, 22, 64, 5)
            pyxel.rect(base + 50, 64, 18, 50, 5)
            pyxel.rect(base + 72, 54, 20, 60, 5)
            pyxel.line(base + 2, 58, base + 19, 58, 12)
            pyxel.line(base + 24, 50, base + 45, 50, 12)
            pyxel.line(base + 50, 64, base + 67, 64, 12)
            pyxel.line(base + 72, 54, base + 91, 54, 12)
            for wy in (56, 64, 72):
                pyxel.pset(base + 30, wy, 1)
                pyxel.pset(base + 38, wy, 1)
                pyxel.pset(base + 80, wy + 4, 1)

        cx, cy = 128, 36
        pyxel.rect(cx - 11, cy - 10, 23, 88, 5)
        pyxel.rectb(cx - 11, cy - 10, 23, 88, 1)
        pyxel.tri(cx - 12, cy - 10, cx, cy - 22, cx + 12, cy - 10, 5)
        pyxel.line(cx - 12, cy - 10, cx, cy - 22, 12)
        pyxel.line(cx, cy - 22, cx + 12, cy - 10, 12)
        pyxel.circ(cx, cy, 8, 6)
        pyxel.circ(cx, cy, 7, 7)
        pyxel.circb(cx, cy, 8, 12)
        pyxel.pset(cx, cy - 6, 1)
        pyxel.pset(cx + 6, cy, 1)
        pyxel.pset(cx, cy + 6, 1)
        pyxel.pset(cx - 6, cy, 1)
        pyxel.line(cx, cy, cx, cy - 5, 1)
        pyxel.line(cx, cy, cx - 3, cy - 4, 8)

    pyxel.rect(0, 114, SCREEN_W, 6, 6)
    pyxel.line(0, 114, SCREEN_W - 1, 114, 7)

    for i in range(14):
        sx = int((i * 29 - scroll * 0.45 - tick * 0.35) % SCREEN_W)
        sy = int(
            (HUD_H + (i * 19 + tick * (1 if i % 2 == 0 else 0.6))) % (SCREEN_H - 6)
        )
        pyxel.pset(sx, sy, 7 if i % 3 == 0 else 6)


def _draw_houses(state: GameState) -> None:
    for house in state.houses:
        sx = round(house.route_x - state.distance)
        if sx + HOUSE_W < 0 or sx > SCREEN_W:
            continue
        sy = round(house.y)
        prof = HOUSE_PROFILES[house.variant]
        pyxel.blt(sx, sy, 1, prof.u, prof.v, HOUSE_W, HOUSE_H, 0)
        bottom = sy + HOUSE_H
        if bottom < 115:
            wall_x, wall_w = prof.wall_span
            pyxel.rect(sx + wall_x, bottom, wall_w, 115 - bottom, 1)
        if house.served:
            for wx, wy, ww, wh in prof.windows:
                pyxel.rect(sx + wx, sy + wy, ww, wh, 10)
                if ww >= 4 and wh >= 4:
                    pyxel.pset(sx + wx + 1, sy + wy + 1, 7)
                if house.chimney_hit:
                    pyxel.pset(sx + wx, sy + wy, 7)


def _draw_stroke(cx: int, cy: int, phase: int, col_outer: int, col_mid: int) -> None:
    if phase == 0:
        pts = ((cx - 1, cy), (cx, cy), (cx + 1, cy))
    elif phase == 1:
        pts = ((cx - 1, cy + 1), (cx, cy), (cx + 1, cy - 1))
    elif phase == 2:
        pts = ((cx, cy - 1), (cx, cy), (cx, cy + 1))
    else:
        pts = ((cx - 1, cy - 1), (cx, cy), (cx + 1, cy + 1))
    for idx, (px, py) in enumerate(pts):
        if 0 <= px < SCREEN_W and 0 <= py < SCREEN_H:
            pyxel.pset(px, py, col_mid if idx == 1 else col_outer)


def _draw_effects(state: GameState) -> None:
    for eff in state.effects:
        cx = round(eff.cx)
        cy = round(eff.cy)

        if eff.kind == "ufo":
            cel = select_cel(eff.age, UFO_EXP_ENDS)
            if cel is None:
                continue
            bank, u0, v0, w, h = SPR_UFO_EXP
            pyxel.blt(cx - w // 2, cy - h // 2, bank, u0 + cel * w, v0, w, h, 0)
            t = eff.age - 2
            if t >= 0:
                for p_idx, (_, ox, oy, vx, vy) in enumerate(UFO_FRAGMENTS):
                    pos = fragment_position(cx, cy, ox, oy, vx, vy, 0, eff.age, 2)
                    if pos is not None:
                        phase = ((t // 2) + p_idx) % 4
                        _draw_stroke(pos[0], pos[1], phase, 3, 11)

        elif eff.kind == "sleigh":
            cel = select_cel(eff.age, SLEIGH_DEATH_ENDS)
            if cel is None:
                continue
            bank, u0, v0, w, h = SPR_SLEIGH_DEATH
            pyxel.blt(cx - w // 2, cy - h // 2, bank, u0 + cel * w, v0, w, h, 0)
            t = eff.age - 3
            if t >= 0:
                for p_idx, (fkind, ox, oy, vx, vy) in enumerate(SLEIGH_FRAGMENTS):
                    pos = fragment_position(cx, cy, ox, oy, vx, vy, 1, eff.age, 3)
                    if pos is None:
                        continue
                    fx, fy = pos
                    if fkind == "runner":
                        phase = ((t // 2) + p_idx) % 4
                        _draw_stroke(fx, fy, phase, 8, 10)
                    elif fkind == "parcel":
                        for py in range(fy - 1, fy + 2):
                            for px in range(fx - 1, fx + 2):
                                if 0 <= px < SCREEN_W and 0 <= py < SCREEN_H:
                                    col = 8 if (px == fx or py == fy) else 10
                                    pyxel.pset(px, py, col)
                    elif fkind == "ribbon":
                        phase = ((t // 2) + p_idx) % 2
                        pts = (
                            ((fx, fy), (fx + 1, fy))
                            if phase == 0
                            else ((fx, fy), (fx, fy + 1))
                        )
                        for px, py in pts:
                            if 0 <= px < SCREEN_W and 0 <= py < SCREEN_H:
                                pyxel.pset(px, py, 14)

        elif eff.kind == "spark":
            cel = select_cel(eff.age, SPARK_ENDS)
            if cel is None:
                continue
            bank, u0, v0, w, h = SPR_SPARK
            rise = eff.age // 2
            pyxel.blt(cx - w // 2, cy - h // 2 - rise, bank, u0 + cel * w, v0, w, h, 0)


def _draw_hud(state: GameState) -> None:
    level = state.current_level()
    total_houses = len(state.houses)
    quota_met = state.level_deliveries >= level.quota

    pyxel.rect(0, 0, SCREEN_W, HUD_H, 1)
    pyxel.line(0, HUD_H - 1, SCREEN_W - 1, HUD_H - 1, 5)

    pyxel.text(2, 2, f"L{level.number}", 7)

    deliv_col = 11 if quota_met else 10
    pyxel.text(13, 2, f"{state.level_deliveries}/{total_houses}", deliv_col)
    pyxel.text(36, 2, f"Q{level.quota}", 11 if quota_met else 6)

    pyxel.text(60, 2, f"SCR {state.score:05d}", 7)

    total_pips = max(state.settings.start_lives, state.lives)
    pyxel.text(122, 2, "LV", 6)
    if total_pips <= 3:
        for i in range(total_pips):
            lx = 133 + i * 8
            col = 8 if i < state.lives else 5
            pyxel.rect(lx, 3, 5, 4, col)
            pyxel.pset(lx + 1, 2, col)
            pyxel.pset(lx + 3, 2, col)
            pyxel.pset(lx + 2, 7, col)
            if i < state.lives:
                pyxel.pset(lx + 1, 3, 14)
    else:
        pyxel.text(133, 2, f"x{state.lives}", 8)


def _draw_center_text(y: int, text: str, col: int, shadow: int | None = None) -> None:
    x = (SCREEN_W - len(text) * 4) // 2
    if shadow is not None:
        pyxel.text(x + 1, y + 1, text, shadow)
    pyxel.text(x, y, text, col)


def _draw_high_score_rows(
    state: GameState, start_y: int, highlight_rank: int = -1
) -> None:
    if not state.high_scores:
        _draw_center_text(start_y + 10, "NO HIGH SCORES YET", 6)
        return
    for idx, entry in enumerate(state.high_scores):
        tag = "WIN" if entry.won else f"L{entry.level} "
        row = f"{idx + 1}. {entry.initials}  {entry.score:05d}  {tag}"
        col = 10 if idx == highlight_rank else (7 if idx == 0 else 6)
        _draw_center_text(start_y + idx * 7, row, col)


def _draw_title(state: GameState) -> None:
    cfg = state.settings
    _draw_sky_and_scenery("cottage", state.tick * 0.5, state.tick)
    for idx in range(3):
        hx = 12 + idx * 52
        prof = HOUSE_PROFILES[idx]
        pyxel.blt(hx, 84, 1, prof.u, prof.v, HOUSE_W, HOUSE_H, 0)
        for wx, wy, ww, wh in prof.windows:
            pyxel.rect(hx + wx, 84 + wy, ww, wh, 10)

    if state.show_title_scores:
        pyxel.rect(12, 14, 136, 86, 1)
        pyxel.rectb(12, 14, 136, 86, 10)
        _draw_center_text(20, "HIGH SCORES", 10, shadow=8)
        _draw_high_score_rows(state, 34)
        _draw_center_text(78, "H: BACK", 6)
        _draw_center_text(88, start_prompt_text(cfg, "TO START"), 7)
        return

    sleigh_frame = (state.tick // 6) % 2
    bob = round(math.sin(state.tick * 0.12) * 2)
    pyxel.blt(22, 35 + bob, 0, sleigh_frame * SANTA_W, 0, SANTA_W, SANTA_H, 0)
    pyxel.line(54, 41 + bob, 66, 41 + bob, 8)
    pyxel.line(55, 41 + bob, 64, 41 + bob, 7)

    ufo_frame = (state.tick // 5) % 2
    ufo_bob = round(math.cos(state.tick * 0.15) * 2)
    pyxel.blt(118, 37 + ufo_bob, 0, ufo_frame * SAUCER_W, 16, SAUCER_W, SAUCER_H, 0)

    _draw_center_text(5, "SANTA VS ALIENS", 10, shadow=8)
    _draw_center_text(14, "DELIVER GIFTS IN 3 TOWNS!", 7, shadow=1)
    if state.high_scores:
        top = state.high_scores[0]
        _draw_center_text(
            22, f"TOP {top.initials} {top.score:05d} (H:SCORES)", 10, shadow=1
        )
    else:
        _draw_center_text(22, "MEET EACH QUOTA TO WIN", 6, shadow=1)

    # Dynamic control hints derived directly from main.py Settings
    move_line, action_line = controls_hint_lines(cfg)
    pyxel.rect(4, 54, 152, 29, 1)
    pyxel.rectb(4, 54, 152, 29, 6)
    _draw_center_text(57, move_line, 6)
    _draw_center_text(65, action_line, 7)
    start_hint = start_prompt_text(cfg, "TO START")
    _draw_center_text(74, start_hint, 10 if (state.tick // 12) % 2 == 0 else 7)


def _draw_playfield(state: GameState) -> None:
    level = state.current_level()
    _draw_sky_and_scenery(level.theme, state.distance, state.tick)
    _draw_houses(state)

    g_frame = (state.tick // 5) % 2
    for gift in state.gifts:
        gx = round(gift.x) - 4
        gy = round(gift.y) - 4
        pyxel.blt(gx, gy, 0, g_frame * 8, 24, 8, 8, 0)

    for laser in state.lasers:
        lx = round(laser.x)
        ly = round(laser.y)
        pyxel.line(lx, ly - 1, lx + int(LASER_W) - 2, ly - 1, 8)
        pyxel.line(lx, ly + 1, lx + int(LASER_W) - 2, ly + 1, 8)
        pyxel.line(lx, ly, lx + int(LASER_W) - 1, ly, 7)

    b_frame = (state.tick // 3) % 2
    for bolt in state.bolts:
        bx = round(bolt.x) - 4
        by = round(bolt.y) - 4
        pyxel.blt(bx, by, 0, b_frame * 8, 80, 8, 8, 0)

    for ufo in state.ufos:
        ux = round(ufo.x)
        uy = round(ufo.y)
        if ufo.fire_phase in ("warning", "volley_gap"):
            cel = (ufo.warning_elapsed // CHARGE_CEL_PERIOD) % 2
            pyxel.blt(ux, uy, 0, cel * SAUCER_W, 88, SAUCER_W, SAUCER_H, 0)
        else:
            cel = (state.tick // 6) % 2
            pyxel.blt(ux, uy, 0, cel * SAUCER_W, 16, SAUCER_W, SAUCER_H, 0)

    active_mode = state.paused_from_mode if state.mode == MODE_PAUSED else state.mode
    if active_mode == MODE_PLAYING:
        sleigh = state.sleigh
        show_sleigh = True
        if sleigh.invuln_ticks > 0:
            show_sleigh = (state.tick // 3) % 2 == 0
        if show_sleigh:
            sx = round(sleigh.x)
            sy = round(sleigh.y)
            s_frame = (state.tick // 5) % 2
            pyxel.blt(sx, sy, 0, s_frame * SANTA_W, 0, SANTA_W, SANTA_H, 0)
            if sleigh.invuln_ticks > 0:
                pyxel.rectb(sx, sy, SANTA_W, SANTA_H, 6)

    _draw_effects(state)

    if active_mode == MODE_PLAYING and state.level_banner_ticks > 0:
        pyxel.rect(20, 18, 120, 14, 1)
        pyxel.rectb(20, 18, 120, 14, 10)
        _draw_center_text(22, f"L{level.number}: {level.name}", 7)

    if state.mode == MODE_PAUSED:
        pyxel.rect(26, 40, 108, 36, 1)
        pyxel.rectb(26, 40, 108, 36, 10)
        _draw_center_text(47, "PAUSED", 10, shadow=8)
        _draw_center_text(60, pause_resume_text(state.settings), 7)

    _draw_hud(state)


def _draw_initials_entry(state: GameState) -> None:
    cfg = state.settings
    _draw_center_text(52, "NEW HIGH SCORE!", 10, shadow=8)

    box_w = 14
    box_h = 14
    gap = 6
    start_x = (SCREEN_W - (3 * box_w + 2 * gap)) // 2
    box_y = 63
    for i in range(3):
        bx = start_x + i * (box_w + gap)
        active = i == state.initials_cursor
        border = 10 if active and (state.tick // 8) % 2 == 0 else (7 if active else 5)
        pyxel.rect(bx, box_y, box_w, box_h, 0)
        pyxel.rectb(bx, box_y, box_w, box_h, border)
        pyxel.text(bx + 5, box_y + 4, state.initials_chars[i], 10 if active else 7)
        if active:
            cx = bx + box_w // 2
            pyxel.tri(cx, box_y - 3, cx - 2, box_y - 1, cx + 2, box_y - 1, 10)
            pyxel.tri(
                cx,
                box_y + box_h + 2,
                cx - 2,
                box_y + box_h,
                cx + 2,
                box_y + box_h,
                10,
            )

    _draw_center_text(83, "TYPE OR ARROWS", 6)
    _draw_center_text(94, start_prompt_text(cfg, "SAVE SCORE"), 10)


def _draw_summary_screen(state: GameState) -> None:
    cfg = state.settings
    level = state.current_level()
    _draw_sky_and_scenery(level.theme, state.distance, state.tick)

    if state.mode == MODE_LEVEL_CLEAR:
        pyxel.rect(10, 14, 140, 92, 1)
        pyxel.rectb(10, 14, 140, 92, 11)
        _draw_center_text(20, f"{level.name} CLEAR!", 11, shadow=0)
        _draw_center_text(
            32,
            f"DELIVERED: {state.level_deliveries}/{len(state.houses)} (Q:{level.quota})",
            7,
        )
        _draw_center_text(42, f"CHIMNEY BONUS: {state.level_chimneys}", 10)
        _draw_center_text(52, f"UFOS DOWN: {state.level_ufos}", 6)
        _draw_center_text(64, f"SCORE: {state.score}", 7)
        _draw_center_text(74, f"LIVES LEFT: {state.lives}", 14)
        next_name = state.levels[state.level_index + 1].name
        _draw_center_text(86, f"NEXT: {next_name}", 10)
        _draw_center_text(96, start_prompt_text(cfg, "CONTINUE"), 7)
        return

    # Victory or Game Over (supports inline high-score initials entry & leaderboard)
    pyxel.rect(8, 10, 144, 100, 1)
    border = 11 if state.mode == MODE_VICTORY else 8
    pyxel.rectb(8, 10, 144, 100, border)

    total_houses = state.total_campaign_houses()
    if state.mode == MODE_VICTORY:
        _draw_center_text(14, "CHRISTMAS SAVED!", 10, shadow=8)
        _draw_center_text(23, "ALL 3 TOWNS DELIVERED!", 11)
    else:
        _draw_center_text(14, "GAME OVER", 8, shadow=0)
        if state.game_over_reason == "missed_quota":
            _draw_center_text(
                23,
                f"DELIVERIES SHORT ({state.missed_actual}/{state.missed_required})",
                10,
            )
        else:
            _draw_center_text(23, "OUT OF LIVES", 14)

    _draw_center_text(
        32, f"SCORE:{state.score}  DELIV:{state.total_deliveries}/{total_houses}", 7
    )
    _draw_center_text(40, f"CHIMNEY:{state.total_chimneys}  UFOS:{state.total_ufos}", 6)

    if state.entering_initials:
        _draw_initials_entry(state)
    else:
        _draw_center_text(49, "HIGH SCORES", 10)
        _draw_high_score_rows(state, 57, highlight_rank=state.last_high_score_rank)
        verb = "PLAY AGAIN" if state.mode == MODE_VICTORY else "RESTART"
        col = 10 if state.mode == MODE_VICTORY else 7
        _draw_center_text(97, start_prompt_text(cfg, verb), col)


def draw_game(state: GameState) -> None:
    """Pure renderer for any GameState."""
    if state.mode == MODE_TITLE:
        _draw_title(state)
    elif state.mode in (MODE_PLAYING, MODE_DYING, MODE_PAUSED):
        _draw_playfield(state)
    else:
        _draw_summary_screen(state)
