"""Pure Python simulation rules, swept collisions, UFO firing, pause, and high scores."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from highscores import (
    ALPHABET,
    HighScoreBackend,
    HighScoreEntry,
    MemoryHighScoreStore,
    insert_high_score,
    qualifies_for_high_score,
)
from levels import HOUSE_PROFILES, HOUSE_W, LevelDef, Rect, build_levels
from settings import (
    CHIMNEY_SPARK_TICKS,
    HUD_H,
    INVULN_TICKS,
    LASER_H,
    LASER_W,
    MODE_DYING,
    MODE_GAME_OVER,
    MODE_LEVEL_CLEAR,
    MODE_PAUSED,
    MODE_PLAYING,
    MODE_TITLE,
    MODE_VICTORY,
    PLAYER_START_X,
    PLAYER_START_Y,
    RESPAWN_X,
    RESPAWN_Y,
    ROUTE_END_MAX_TICKS,
    SCREEN_H,
    SCREEN_W,
    SLEIGH_DEATH_TICKS,
    UFO_EXPLOSION_TICKS,
    VOLLEY_GAP_TICKS,
    Settings,
)

# Actor dimensions and anchors (docs/art-direction.md)
SANTA_W = 32
SANTA_H = 16
NOSE_ANCHOR = (31, 6)
GIFT_RELEASE_ANCHOR = (7, 14)

SAUCER_W = 16
SAUCER_H = 8

# Compact collision hulls local to sprite top-left
SANTA_HULL = (4, 3, 24, 10)
SAUCER_HULL = (1, 1, 14, 6)

# Candidate open-sky altitudes when picking a safe respawn spot
RESPAWN_CANDIDATE_YS = (RESPAWN_Y, 38.0, 14.0, 50.0)
RESPAWN_UFO_CLEARANCE = 18.0
INVULN_UFO_MARGIN = 2.0

# Explosion cel hold tables (exclusive upper age bounds, docs/architecture/explosions.md)
UFO_EXP_ENDS = (2, 5, 10)
SLEIGH_DEATH_ENDS = (3, 8, 15, 23)
SPARK_ENDS = (4, 8, 12)

# Fragment definitions: (kind, offset_x, offset_y, vx, vy) in quarter-pixels/tick
UFO_FRAGMENTS = (
    ("rim", -4, 0, -5, -3),
    ("rim", 4, 0, 5, -4),
)
SLEIGH_FRAGMENTS = (
    ("runner", -5, 2, -4, -5),
    ("parcel", -3, 0, -3, -9),
    ("ribbon", 2, -1, 4, -7),
    ("parcel", 5, 0, 3, -5),
)


@dataclass
class Controls:
    left: bool = False
    right: bool = False
    up: bool = False
    down: bool = False
    drop: bool = False
    fire: bool = False
    enter: bool = False
    pause: bool = False
    scores: bool = False
    up_press: bool = False
    down_press: bool = False
    left_press: bool = False
    right_press: bool = False
    typed_char: str = ""
    backspace: bool = False


@dataclass
class Sleigh:
    x: float = PLAYER_START_X
    y: float = PLAYER_START_Y
    prev_x: float = PLAYER_START_X
    prev_y: float = PLAYER_START_Y
    invuln_ticks: int = 0


@dataclass
class House:
    route_x: float
    y: float
    variant: int
    served: bool = False
    chimney_hit: bool = False


@dataclass
class Gift:
    x: float
    y: float
    prev_x: float
    prev_y: float
    alive: bool = True


@dataclass
class Laser:
    x: float
    y: float
    prev_x: float
    prev_y: float
    alive: bool = True


@dataclass
class Ufo:
    x: float
    y: float
    prev_x: float
    prev_y: float
    base_y: float
    speed_x: float
    pattern: str
    weave_amp: float
    weave_freq: float
    weave_phase: float
    can_fire: bool
    age: int = 0
    alive: bool = True
    fire_phase: str = "ready"
    fire_timer: int = 0
    shots_left: int = 0
    warning_elapsed: int = 0


@dataclass
class Bolt:
    x: float
    y: float
    prev_x: float
    prev_y: float
    speed_x: float
    alive: bool = True


@dataclass
class Effect:
    kind: str  # "ufo", "sleigh", "spark"
    cx: float
    cy: float
    age: int = 0


@dataclass
class GameState:
    settings: Settings = field(default_factory=Settings)
    levels: tuple[LevelDef, ...] = field(default_factory=tuple)
    high_score_store: HighScoreBackend = field(default_factory=MemoryHighScoreStore)

    mode: str = MODE_TITLE
    paused_from_mode: str = MODE_PLAYING
    show_title_scores: bool = False
    tick: int = 0
    level_index: int = 0
    score: int = 0
    lives: int = 3
    total_deliveries: int = 0
    total_chimneys: int = 0
    total_ufos: int = 0

    # Per-level state
    distance: float = 0.0
    prev_distance: float = 0.0
    next_ufo_index: int = 0
    spawns_closed: bool = False
    route_end_ticks: int = 0
    level_deliveries: int = 0
    level_chimneys: int = 0
    level_ufos: int = 0
    level_banner_ticks: int = 0

    # Active actors & effects
    sleigh: Sleigh = field(default_factory=Sleigh)
    houses: list[House] = field(default_factory=list)
    gifts: list[Gift] = field(default_factory=list)
    lasers: list[Laser] = field(default_factory=list)
    ufos: list[Ufo] = field(default_factory=list)
    bolts: list[Bolt] = field(default_factory=list)
    effects: list[Effect] = field(default_factory=list)
    death_effect: Effect | None = None

    # End state & high-score entry details
    game_over_reason: str = ""
    missed_actual: int = 0
    missed_required: int = 0
    high_scores: list[HighScoreEntry] = field(default_factory=list)
    entering_initials: bool = False
    initials_chars: list[str] = field(default_factory=lambda: ["A", "A", "A"])
    initials_cursor: int = 0
    last_high_score_rank: int = -1

    def __post_init__(self) -> None:
        if not self.levels:
            self.levels = build_levels(self.settings)
        self.lives = self.settings.start_lives
        if not self.high_scores:
            self.high_scores = self.high_score_store.load()

    def current_level(self) -> LevelDef:
        return self.levels[self.level_index]

    def total_campaign_houses(self) -> int:
        return sum(len(lvl.houses) for lvl in self.levels)


# ---------------------------------------------------------------------------
# Pure collision and geometry helpers
# ---------------------------------------------------------------------------


def sleigh_hull(x: float, y: float) -> Rect:
    hx, hy, hw, hh = SANTA_HULL
    return Rect(x + hx, y + hy, hw, hh)


def saucer_hull(x: float, y: float) -> Rect:
    hx, hy, hw, hh = SAUCER_HULL
    return Rect(x + hx, y + hy, hw, hh)


def gift_rect(x: float, y: float) -> Rect:
    return Rect(x - 2.0, y - 2.0, 5.0, 5.0)


def laser_rect(x: float, y: float) -> Rect:
    return Rect(x, y - 1.0, LASER_W, LASER_H)


def bolt_rect(x: float, y: float) -> Rect:
    return Rect(x - 3.0, y - 2.0, 6.0, 4.0)


def translate_rect(r: Rect, ox: float, oy: float) -> Rect:
    return Rect(r.x + ox, r.y + oy, r.w, r.h)


def expand_rect(r: Rect, margin: float) -> Rect:
    return Rect(r.x - margin, r.y - margin, r.w + 2.0 * margin, r.h + 2.0 * margin)


def rects_overlap(a: Rect, b: Rect) -> bool:
    return a.x < b.x + b.w and a.x + a.w > b.x and a.y < b.y + b.h and a.y + a.h > b.y


def sweep_aabb(a0: Rect, a1: Rect, b0: Rect, b1: Rect) -> float | None:
    """Return earliest contact fraction t in [0, 1] between two moving AABBs, or None."""
    rdx = (a1.x - a0.x) - (b1.x - b0.x)
    rdy = (a1.y - a0.y) - (b1.y - b0.y)

    if rdx == 0.0:
        if a0.x + a0.w <= b0.x or a0.x >= b0.x + b0.w:
            return None
        tx0, tx1 = 0.0, 1.0
    else:
        t1 = (b0.x - (a0.x + a0.w)) / rdx
        t2 = (b0.x + b0.w - a0.x) / rdx
        tx0, tx1 = (t1, t2) if t1 <= t2 else (t2, t1)

    if rdy == 0.0:
        if a0.y + a0.h <= b0.y or a0.y >= b0.y + b0.h:
            return None
        ty0, ty1 = 0.0, 1.0
    else:
        t1 = (b0.y - (a0.y + a0.h)) / rdy
        t2 = (b0.y + b0.h - a0.y) / rdy
        ty0, ty1 = (t1, t2) if t1 <= t2 else (t2, t1)

    t_enter = max(0.0, tx0, ty0)
    t_exit = min(1.0, tx1, ty1)
    if t_enter < t_exit:
        return t_enter
    return None


# ---------------------------------------------------------------------------
# Explosion & fragment helpers (docs/architecture/explosions.md)
# ---------------------------------------------------------------------------


def select_cel(age: int, end_ticks: tuple[int, ...]) -> int | None:
    """Return the cel index for integer age, or None if expired."""
    for idx, end in enumerate(end_ticks):
        if age < end:
            return idx
    return None


def fragment_position(
    center_x: int,
    center_y: int,
    offset_x: int,
    offset_y: int,
    vx: int,
    vy: int,
    gravity: int,
    age: int,
    launch_age: int,
) -> tuple[int, int] | None:
    """Compute exact integer fragment position from burst age alone."""
    t = age - launch_age
    if t < 0:
        return None
    x = center_x + offset_x + (t * vx) // 4
    y = center_y + offset_y + (t * vy + gravity * t * (t - 1) // 2) // 4
    return (x, y)


# ---------------------------------------------------------------------------
# Safe respawn & hazard-clearance helpers
# ---------------------------------------------------------------------------


def _sleigh_overlaps_solid_hazard(
    state: GameState,
    x: float | None = None,
    y: float | None = None,
    ufo_margin: float = INVULN_UFO_MARGIN,
) -> bool:
    """Return True if Santa's hull overlaps any live UFO (with margin) or house."""
    sx = state.sleigh.x if x is None else x
    sy = state.sleigh.y if y is None else y
    hull = sleigh_hull(sx, sy)

    for ufo in state.ufos:
        if not ufo.alive:
            continue
        if rects_overlap(hull, expand_rect(saucer_hull(ufo.x, ufo.y), ufo_margin)):
            return True

    for house in state.houses:
        hx = house.route_x - state.distance
        if hx + HOUSE_W < -4 or hx > SCREEN_W + 4:
            continue
        prof = HOUSE_PROFILES[house.variant]
        for solid in prof.solid_rects:
            if rects_overlap(hull, translate_rect(solid, hx, house.y)):
                return True

    return False


def _choose_respawn_y(state: GameState) -> float:
    """Pick a clear open-sky respawn altitude on the left, preferring RESPAWN_Y."""
    if not _sleigh_overlaps_solid_hazard(
        state, RESPAWN_X, RESPAWN_Y, ufo_margin=RESPAWN_UFO_CLEARANCE
    ):
        return RESPAWN_Y

    best_y = RESPAWN_Y
    best_dist = -1.0
    for cand_y in RESPAWN_CANDIDATE_YS:
        if _sleigh_overlaps_solid_hazard(state, RESPAWN_X, cand_y, ufo_margin=0.0):
            continue
        cx = RESPAWN_X + SANTA_HULL[0] + SANTA_HULL[2] / 2.0
        cy = cand_y + SANTA_HULL[1] + SANTA_HULL[3] / 2.0
        live_ufos = [u for u in state.ufos if u.alive]
        if not live_ufos:
            return cand_y
        min_d = min(
            math.hypot((u.x + SAUCER_W / 2.0) - cx, (u.y + SAUCER_H / 2.0) - cy)
            for u in live_ufos
        )
        if min_d > best_dist:
            best_dist = min_d
            best_y = cand_y
    return best_y


# ---------------------------------------------------------------------------
# Campaign & level lifecycle
# ---------------------------------------------------------------------------


def load_level(state: GameState, level_index: int) -> None:
    """Initialize a level while preserving campaign score and remaining lives."""
    state.level_index = level_index
    level = state.levels[level_index]
    state.distance = 0.0
    state.prev_distance = 0.0
    state.next_ufo_index = 0
    state.spawns_closed = False
    state.route_end_ticks = 0
    state.level_deliveries = 0
    state.level_chimneys = 0
    state.level_ufos = 0
    state.level_banner_ticks = 60

    state.sleigh = Sleigh(
        x=PLAYER_START_X,
        y=PLAYER_START_Y,
        prev_x=PLAYER_START_X,
        prev_y=PLAYER_START_Y,
        invuln_ticks=0,
    )
    state.houses = [
        House(route_x=h.route_x, y=h.y, variant=h.variant) for h in level.houses
    ]
    state.gifts.clear()
    state.lasers.clear()
    state.ufos.clear()
    state.bolts.clear()
    state.effects.clear()
    state.death_effect = None
    state.mode = MODE_PLAYING


def start_new_campaign(state: GameState, settings: Settings | None = None) -> None:
    """Reset campaign counters and launch Level 1 (Tinsel Lane)."""
    if settings is not None:
        state.settings = settings
        state.levels = build_levels(settings)
    state.show_title_scores = False
    state.score = 0
    state.lives = state.settings.start_lives
    state.total_deliveries = 0
    state.total_chimneys = 0
    state.total_ufos = 0
    state.game_over_reason = ""
    state.missed_actual = 0
    state.missed_required = 0
    state.entering_initials = False
    state.initials_cursor = 0
    state.last_high_score_rank = -1
    load_level(state, 0)


def _enter_ending(state: GameState, ending_mode: str) -> None:
    state.mode = ending_mode
    state.last_high_score_rank = -1
    if qualifies_for_high_score(state.score, state.high_scores):
        state.entering_initials = True
        state.initials_cursor = 0
    else:
        state.entering_initials = False


def _step_initials_entry(
    state: GameState, controls: Controls, events: list[str]
) -> None:
    if controls.enter:
        initials = "".join(state.initials_chars)
        updated, rank = insert_high_score(
            state.high_scores,
            initials=initials,
            score=state.score,
            level=state.level_index + 1,
            won=(state.mode == MODE_VICTORY),
        )
        state.high_scores = updated
        state.last_high_score_rank = rank
        state.high_score_store.save(state.high_scores)
        state.entering_initials = False
        events.append("high_score_saved")
        return

    if controls.typed_char and controls.typed_char in ALPHABET:
        state.initials_chars[state.initials_cursor] = controls.typed_char
        if state.initials_cursor < 2:
            state.initials_cursor += 1
    elif controls.backspace:
        if state.initials_cursor > 0:
            state.initials_cursor -= 1
        state.initials_chars[state.initials_cursor] = "A"
    else:
        if controls.left_press:
            state.initials_cursor = (state.initials_cursor - 1) % 3
        elif controls.right_press:
            state.initials_cursor = (state.initials_cursor + 1) % 3
        if controls.up_press:
            idx = ALPHABET.index(state.initials_chars[state.initials_cursor])
            state.initials_chars[state.initials_cursor] = ALPHABET[
                (idx + 1) % len(ALPHABET)
            ]
        elif controls.down_press:
            idx = ALPHABET.index(state.initials_chars[state.initials_cursor])
            state.initials_chars[state.initials_cursor] = ALPHABET[
                (idx - 1) % len(ALPHABET)
            ]


# ---------------------------------------------------------------------------
# Core simulation step (pure Python, deterministic at 30 Hz)
# ---------------------------------------------------------------------------


def _last_roof_left_screen(state: GameState) -> bool:
    if not state.houses:
        return True
    last_right = max(
        h.route_x + HOUSE_PROFILES[h.variant].max_delivery_x for h in state.houses
    )
    return (last_right - state.distance) <= 0.0


def _advance_effects(state: GameState) -> None:
    kept: list[Effect] = []
    for eff in state.effects:
        eff.age += 1
        if (
            eff.kind == "ufo"
            and eff.age < UFO_EXPLOSION_TICKS
            or eff.kind == "spark"
            and eff.age < CHIMNEY_SPARK_TICKS
            or eff.kind == "sleigh"
            and eff.age < SLEIGH_DEATH_TICKS
        ):
            kept.append(eff)
    state.effects = kept


def _spawn_scheduled_ufos(state: GameState, level: LevelDef) -> None:
    if state.spawns_closed:
        return
    while state.next_ufo_index < len(level.ufo_spawns):
        spec = level.ufo_spawns[state.next_ufo_index]
        if state.distance < spec.spawn_distance:
            break
        spawn_x = float(SCREEN_W + 2)
        spawn_y = spec.y + spec.weave_amp * math.sin(spec.weave_phase)
        state.ufos.append(
            Ufo(
                x=spawn_x,
                y=spawn_y,
                prev_x=spawn_x,
                prev_y=spawn_y,
                base_y=spec.y,
                speed_x=spec.speed_x,
                pattern=spec.pattern,
                weave_amp=spec.weave_amp,
                weave_freq=spec.weave_freq,
                weave_phase=spec.weave_phase,
                can_fire=spec.can_fire,
            )
        )
        state.next_ufo_index += 1


def _resolve_gifts(state: GameState, events: list[str]) -> None:
    cfg = state.settings
    for gift in state.gifts:
        if not gift.alive:
            continue
        g0 = gift_rect(gift.prev_x, gift.prev_y)
        g1 = gift_rect(gift.x, gift.y)
        best_hit: tuple[float, int, House, bool] | None = None

        for house in state.houses:
            hx0 = house.route_x - state.prev_distance
            hx1 = house.route_x - state.distance
            if hx1 + HOUSE_W < -8 or hx0 > SCREEN_W + 8:
                continue
            prof = HOUSE_PROFILES[house.variant]

            # Test painted chimney opening (priority 0 on tie)
            c0 = translate_rect(prof.chimney_opening, hx0, house.y)
            c1 = translate_rect(prof.chimney_opening, hx1, house.y)
            tc = sweep_aabb(g0, g1, c0, c1)
            if tc is not None:
                cand = (tc, 0, house, True)
                if best_hit is None or (cand[0], cand[1]) < (best_hit[0], best_hit[1]):
                    best_hit = cand

            # Test every compact painted roof strip (priority 1 on tie)
            for surf in prof.roof_surfaces:
                r0 = translate_rect(surf, hx0, house.y)
                r1 = translate_rect(surf, hx1, house.y)
                tr = sweep_aabb(g0, g1, r0, r1)
                if tr is not None:
                    cand = (tr, 1, house, False)
                    if best_hit is None or (cand[0], cand[1]) < (
                        best_hit[0],
                        best_hit[1],
                    ):
                        best_hit = cand

        if best_hit is not None:
            _, _, house, is_chimney = best_hit
            gift.alive = False
            if not house.served:
                house.served = True
                state.level_deliveries += 1
                state.total_deliveries += 1
                if is_chimney:
                    house.chimney_hit = True
                    state.score += cfg.score_chimney
                    state.level_chimneys += 1
                    state.total_chimneys += 1
                    prof = HOUSE_PROFILES[house.variant]
                    sx = house.route_x - state.distance + prof.spark_anchor[0]
                    sy = house.y + prof.spark_anchor[1]
                    state.effects.append(Effect(kind="spark", cx=sx, cy=sy, age=0))
                    events.append("chimney_delivery")
                else:
                    state.score += cfg.score_roof
                    events.append("roof_delivery")
        elif gift.y > SCREEN_H + 8 or gift.y < -8:
            gift.alive = False


def _resolve_lasers(state: GameState, events: list[str]) -> None:
    cfg = state.settings
    for laser in state.lasers:
        if not laser.alive:
            continue
        l0 = laser_rect(laser.prev_x, laser.prev_y)
        l1 = laser_rect(laser.x, laser.y)
        best_t: float | None = None
        best_ufo: Ufo | None = None

        for ufo in state.ufos:
            if not ufo.alive:
                continue
            u0 = saucer_hull(ufo.prev_x, ufo.prev_y)
            u1 = saucer_hull(ufo.x, ufo.y)
            t = sweep_aabb(l0, l1, u0, u1)
            if t is not None and (best_t is None or t < best_t):
                best_t = t
                best_ufo = ufo

        if best_ufo is not None:
            laser.alive = False
            best_ufo.alive = False
            state.score += cfg.score_ufo
            state.level_ufos += 1
            state.total_ufos += 1
            hull = saucer_hull(best_ufo.x, best_ufo.y)
            state.effects.append(
                Effect(
                    kind="ufo",
                    cx=hull.x + hull.w / 2.0,
                    cy=hull.y + hull.h / 2.0,
                    age=0,
                )
            )
            events.append("ufo_explosion")
        elif laser.x > SCREEN_W + 8:
            laser.alive = False


def _update_ufo_firing(state: GameState, level: LevelDef, events: list[str]) -> None:
    sleigh_right = state.sleigh.x + SANTA_HULL[0] + SANTA_HULL[2]
    for ufo in state.ufos:
        if not ufo.alive or not ufo.can_fire:
            continue

        if ufo.fire_phase == "ready":
            fully_visible = ufo.x >= 0.0 and (ufo.x + SAUCER_W) <= SCREEN_W
            ahead_of_santa = ufo.x > sleigh_right
            if fully_visible and ahead_of_santa:
                ufo.fire_phase = "warning"
                ufo.fire_timer = level.ufo_warning_ticks
                ufo.shots_left = level.ufo_volley_count
                ufo.warning_elapsed = 0
                events.append("ufo_warning")
        elif ufo.fire_phase in ("warning", "volley_gap"):
            ufo.fire_timer -= 1
            ufo.warning_elapsed += 1
            if ufo.fire_timer <= 0:
                if ufo.x + SAUCER_W > 0.0:
                    bx = ufo.x
                    by = ufo.y + SAUCER_H / 2.0
                    state.bolts.append(
                        Bolt(
                            x=bx,
                            y=by,
                            prev_x=bx,
                            prev_y=by,
                            speed_x=level.ufo_bolt_speed,
                        )
                    )
                ufo.shots_left -= 1
                if ufo.shots_left > 0 and ufo.x + SAUCER_W > 0.0:
                    ufo.fire_phase = "volley_gap"
                    ufo.fire_timer = VOLLEY_GAP_TICKS
                else:
                    ufo.fire_phase = "cooldown"
                    ufo.fire_timer = level.ufo_cooldown_ticks
        elif ufo.fire_phase == "cooldown":
            ufo.fire_timer -= 1
            if ufo.fire_timer <= 0:
                ufo.fire_phase = "ready"


def _resolve_santa_hazards(state: GameState, events: list[str]) -> bool:
    """Resolve bolts, UFO hulls, and solid terrain against Santa. Returns True if lethal."""
    s0 = sleigh_hull(state.sleigh.prev_x, state.sleigh.prev_y)
    s1 = sleigh_hull(state.sleigh.x, state.sleigh.y)
    protected = state.sleigh.invuln_ticks > 0
    lethal = False

    # 1. Hostile bolts
    for bolt in state.bolts:
        if not bolt.alive:
            continue
        b0 = bolt_rect(bolt.prev_x, bolt.prev_y)
        b1 = bolt_rect(bolt.x, bolt.y)
        if sweep_aabb(s0, s1, b0, b1) is not None:
            bolt.alive = False
            if not protected:
                lethal = True
        elif bolt.x < -10:
            bolt.alive = False

    # 2. Live UFO hulls (ramming clears saucer without kill award)
    for ufo in state.ufos:
        if not ufo.alive:
            continue
        u0 = saucer_hull(ufo.prev_x, ufo.prev_y)
        u1 = saucer_hull(ufo.x, ufo.y)
        if sweep_aabb(s0, s1, u0, u1) is not None and not protected:
            ufo.alive = False
            lethal = True

    # 3. Solid house roofs and chimneys
    if not protected:
        for house in state.houses:
            hx0 = house.route_x - state.prev_distance
            hx1 = house.route_x - state.distance
            if hx1 + HOUSE_W < -4 or hx0 > SCREEN_W + 4:
                continue
            prof = HOUSE_PROFILES[house.variant]
            for solid in prof.solid_rects:
                r0 = translate_rect(solid, hx0, house.y)
                r1 = translate_rect(solid, hx1, house.y)
                if sweep_aabb(s0, s1, r0, r1) is not None:
                    lethal = True
                    break
            if lethal:
                break

    if lethal:
        state.lives -= 1
        state.mode = MODE_DYING
        hull = sleigh_hull(state.sleigh.x, state.sleigh.y)
        eff = Effect(
            kind="sleigh",
            cx=hull.x + hull.w / 2.0,
            cy=hull.y + hull.h / 2.0,
            age=0,
        )
        state.death_effect = eff
        state.effects.append(eff)
        events.append("sleigh_crash")
        return True

    return False


def _prune_entities(state: GameState) -> None:
    state.gifts = [g for g in state.gifts if g.alive]
    state.lasers = [laser for laser in state.lasers if laser.alive]
    state.ufos = [u for u in state.ufos if u.alive and (u.x + SAUCER_W) > -8]
    state.bolts = [b for b in state.bolts if b.alive]


def _check_route_completion(
    state: GameState, level: LevelDef, events: list[str]
) -> None:
    if not state.spawns_closed:
        return
    state.route_end_ticks += 1
    if state.gifts and state.route_end_ticks >= ROUTE_END_MAX_TICKS:
        state.gifts.clear()
    if not state.gifts:
        if state.level_deliveries >= level.quota:
            if state.level_index < len(state.levels) - 1:
                state.mode = MODE_LEVEL_CLEAR
                events.append("level_clear")
            else:
                _enter_ending(state, MODE_VICTORY)
                events.append("victory")
        else:
            state.game_over_reason = "missed_quota"
            state.missed_actual = state.level_deliveries
            state.missed_required = level.quota
            _enter_ending(state, MODE_GAME_OVER)
            events.append("game_over")


def step_game(state: GameState, controls: Controls) -> list[str]:
    """Advance the simulation by one 30 Hz tick and return emitted audio events."""
    events: list[str] = []
    cfg = state.settings

    # Pause toggles freeze simulation state and tick counter completely
    if state.mode == MODE_PAUSED:
        if controls.pause or controls.enter:
            state.mode = state.paused_from_mode
            events.append("resume_music")
        return events

    if state.mode in (MODE_PLAYING, MODE_DYING) and controls.pause:
        state.paused_from_mode = state.mode
        state.mode = MODE_PAUSED
        events.append("pause_music")
        return events

    state.tick += 1

    if state.mode == MODE_TITLE:
        if controls.scores:
            state.show_title_scores = not state.show_title_scores
        if controls.enter:
            start_new_campaign(state)
            events.append("start_music")
        return events

    if state.mode == MODE_LEVEL_CLEAR:
        if controls.enter:
            load_level(state, state.level_index + 1)
            events.append("start_music")
        return events

    if state.mode in (MODE_VICTORY, MODE_GAME_OVER):
        if state.entering_initials:
            _step_initials_entry(state, controls, events)
            return events
        if controls.enter:
            start_new_campaign(state)
            events.append("start_music")
        return events

    if state.mode == MODE_DYING:
        # Hold route, actors, and bolts completely still while advancing bursts
        _advance_effects(state)
        if state.death_effect is None or state.death_effect.age >= SLEIGH_DEATH_TICKS:
            state.death_effect = None
            if state.lives > 0:
                state.bolts.clear()
                respawn_y = _choose_respawn_y(state)
                state.sleigh.x = RESPAWN_X
                state.sleigh.y = respawn_y
                state.sleigh.prev_x = RESPAWN_X
                state.sleigh.prev_y = respawn_y
                state.sleigh.invuln_ticks = INVULN_TICKS
                state.mode = MODE_PLAYING
            else:
                state.game_over_reason = "out_of_lives"
                _enter_ending(state, MODE_GAME_OVER)
                events.append("game_over")
        return events

    # --- MODE_PLAYING ---
    level = state.current_level()

    # Advance existing effects (newly spawned effects this tick stay at age 0)
    _advance_effects(state)

    if state.level_banner_ticks > 0:
        state.level_banner_ticks -= 1

    # 1. Advance route; close UFO & gift spawning once the final roof leaves screen
    state.prev_distance = state.distance
    state.distance += level.scroll_speed
    if not state.spawns_closed and _last_roof_left_screen(state):
        state.spawns_closed = True
    _spawn_scheduled_ufos(state, level)

    # 2. Move Santa within visible flight area
    sleigh = state.sleigh
    sleigh.prev_x = sleigh.x
    sleigh.prev_y = sleigh.y
    dx = (1.0 if controls.right else 0.0) - (1.0 if controls.left else 0.0)
    dy = (1.0 if controls.down else 0.0) - (1.0 if controls.up else 0.0)
    sleigh.x = max(
        2.0, min(float(SCREEN_W - SANTA_W - 2), sleigh.x + dx * cfg.player_speed_x)
    )
    sleigh.y = max(
        float(HUD_H + 1),
        min(float(SCREEN_H - SANTA_H), sleigh.y + dy * cfg.player_speed_y),
    )

    # 3. Spawn gift (until final roof leaves screen) and/or nose laser independently
    if controls.drop and not state.spawns_closed:
        gx = sleigh.x + GIFT_RELEASE_ANCHOR[0]
        gy = sleigh.y + GIFT_RELEASE_ANCHOR[1]
        state.gifts.append(Gift(x=gx, y=gy, prev_x=gx, prev_y=gy))
        events.append("gift_drop")

    if controls.fire:
        lx = sleigh.x + NOSE_ANCHOR[0]
        ly = sleigh.y + NOSE_ANCHOR[1]
        state.lasers.append(Laser(x=lx, y=ly, prev_x=lx, prev_y=ly))
        events.append("laser_fire")

    # 4. Advance moving objects, keeping previous positions for swept collision
    for gift in state.gifts:
        gift.prev_x = gift.x
        gift.prev_y = gift.y
        gift.y += cfg.gift_speed_y

    for laser in state.lasers:
        laser.prev_x = laser.x
        laser.prev_y = laser.y
        laser.x += cfg.laser_speed_x

    for ufo in state.ufos:
        ufo.prev_x = ufo.x
        ufo.prev_y = ufo.y
        ufo.age += 1
        ufo.x -= ufo.speed_x
        if ufo.pattern == "weave":
            ufo.y = ufo.base_y + ufo.weave_amp * math.sin(
                ufo.weave_phase + ufo.age * ufo.weave_freq
            )
            ufo.y = max(float(HUD_H + 3), min(70.0, ufo.y))

    for bolt in state.bolts:
        bolt.prev_x = bolt.x
        bolt.prev_y = bolt.y
        bolt.x -= bolt.speed_x

    # 5. Apply gift deliveries and player laser hits BEFORE enemy releases and Santa hazards
    _resolve_gifts(state, events)
    _resolve_lasers(state, events)

    # 6. Update firing timers on still-living UFOs (destroyed saucers cancel pending shots)
    _update_ufo_firing(state, level, events)

    # 7. Resolve Santa hazards (bolts, UFO hulls, solid roofs/chimneys)
    died = _resolve_santa_hazards(state, events)
    _prune_entities(state)

    if died:
        return events

    # 8. Decrement flashing protection timer; hold at 1 while overlapping a UFO or house
    #    so Santa can never materialize solid inside an obstacle.
    if state.sleigh.invuln_ticks > 0:
        if state.sleigh.invuln_ticks == 1 and _sleigh_overlaps_solid_hazard(state):
            state.sleigh.invuln_ticks = 1
        else:
            state.sleigh.invuln_ticks -= 1

    # 9. Resolve route completion once final roof left screen and airborne gifts finish
    _check_route_completion(state, level, events)
    return events
