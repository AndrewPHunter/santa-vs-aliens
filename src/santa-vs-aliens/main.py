"""Santa vs Aliens — Three-level Christmas Eve arcade shooter for Pyxel."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import pyxel

# ---------------------------------------------------------------------------
# Student-editable tuning constants
# ---------------------------------------------------------------------------

SCREEN_W = 160
SCREEN_H = 120
FPS = 30
HUD_H = 11

START_LIVES = 3
PLAYER_SPEED_X = 2.0
PLAYER_SPEED_Y = 2.0
PLAYER_START_X = 16.0
PLAYER_START_Y = 30.0
RESPAWN_X = 16.0
RESPAWN_Y = 24.0

GIFT_SPEED_Y = 2.5
LASER_SPEED_X = 6.0
LASER_W = 8.0
LASER_H = 3.0

SCORE_ROOF = 100
SCORE_CHIMNEY = 150
SCORE_UFO = 25

SLEIGH_DEATH_TICKS = 23
UFO_EXPLOSION_TICKS = 10
CHIMNEY_SPARK_TICKS = 12
INVULN_TICKS = 60
VOLLEY_GAP_TICKS = 8
CHARGE_CEL_PERIOD = 3

# ---------------------------------------------------------------------------
# Sprite table and anchors (matches docs/art-direction.md)
# ---------------------------------------------------------------------------

SPR_SANTA = (0, 0, 0, 32, 16)
SPR_SAUCER = (0, 0, 16, 16, 8)
SPR_GIFT = (0, 0, 24, 8, 8)
SPR_UFO_EXP = (0, 0, 32, 16, 16)
SPR_SPARK = (0, 0, 48, 8, 8)
SPR_SLEIGH_DEATH = (0, 0, 56, 32, 24)
SPR_BOLT = (0, 0, 80, 8, 8)
SPR_CHARGING_SAUCER = (0, 0, 88, 16, 8)

SANTA_W = 32
SANTA_H = 16
NOSE_ANCHOR = (31, 6)
GIFT_RELEASE_ANCHOR = (7, 14)

SAUCER_W = 16
SAUCER_H = 8
HOUSE_W = 32
HOUSE_H = 32

# Compact collision hulls local to sprite top-left
SANTA_HULL = (4, 3, 24, 10)
SAUCER_HULL = (1, 1, 14, 6)

# Audio slots: 0..5 loaded via PCM from audio/, 10..17 & musics 0..2 in .pyxres
SND_MUSIC = 0
SND_DROP = 1
SND_ROOF = 2
SND_CHIMNEY = 3
SND_LASER = 4
SND_UFO_EXPLOSION = 5

SND_UFO_WARN = 10
SND_SLEIGH_CRASH = 11

MSC_LEVEL_CLEAR = 0
MSC_VICTORY = 1
MSC_GAME_OVER = 2

PCM_ASSETS: dict[int, str] = {
    SND_MUSIC: "audio/snowy_hill.wav",
    SND_DROP: "audio/drop_001.ogg",
    SND_ROOF: "audio/confirmation_001.ogg",
    SND_CHIMNEY: "audio/confirmation_002.ogg",
    SND_LASER: "audio/laser4.wav",
    SND_UFO_EXPLOSION: "audio/explosion.wav",
}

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

# Modes
MODE_TITLE = "title"
MODE_PLAYING = "playing"
MODE_DYING = "dying"
MODE_LEVEL_CLEAR = "level_clear"
MODE_VICTORY = "victory"
MODE_GAME_OVER = "game_over"


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Rect:
    x: float
    y: float
    w: float
    h: float


@dataclass(frozen=True)
class HouseProfile:
    name: str
    u: int
    v: int
    chimney_opening: Rect
    chimney_solid: Rect
    roof_surface: Rect
    solid_rects: tuple[Rect, ...]
    windows: tuple[tuple[int, int, int, int], ...]
    spark_anchor: tuple[int, int]


HOUSE_PROFILES: tuple[HouseProfile, ...] = (
    # Variant 0: Tinsel Lane — Broad Detached Cottage
    HouseProfile(
        name="cottage",
        u=0,
        v=0,
        chimney_opening=Rect(21, 7, 7, 3),
        chimney_solid=Rect(21, 8, 7, 8),
        roof_surface=Rect(2, 11, 28, 7),
        solid_rects=(Rect(21, 8, 7, 8), Rect(3, 13, 26, 19)),
        windows=((10, 22, 6, 5),),
        spark_anchor=(24, 7),
    ),
    # Variant 1: Chimney Row — Tall Townhouse
    HouseProfile(
        name="townhouse",
        u=32,
        v=0,
        chimney_opening=Rect(19, 3, 6, 3),
        chimney_solid=Rect(19, 4, 6, 7),
        roof_surface=Rect(4, 9, 24, 5),
        solid_rects=(Rect(19, 4, 6, 7), Rect(5, 10, 22, 22)),
        windows=((9, 17, 4, 4), (19, 17, 4, 4), (19, 26, 4, 3)),
        spark_anchor=(22, 3),
    ),
    # Variant 2: Midnight Heights — Narrow Tower Block
    HouseProfile(
        name="tower",
        u=64,
        v=0,
        chimney_opening=Rect(13, 1, 6, 3),
        chimney_solid=Rect(13, 2, 6, 7),
        roof_surface=Rect(7, 8, 18, 4),
        solid_rects=(Rect(13, 2, 6, 7), Rect(8, 9, 16, 23)),
        windows=((11, 15, 3, 2), (18, 15, 3, 2), (11, 22, 3, 2), (18, 22, 3, 2)),
        spark_anchor=(16, 1),
    ),
)


@dataclass(frozen=True)
class HouseSpec:
    route_x: float
    y: float
    variant: int


@dataclass(frozen=True)
class UfoSpawn:
    spawn_distance: float
    y: float
    speed_x: float
    pattern: str = "straight"
    weave_amp: float = 0.0
    weave_freq: float = 0.0
    weave_phase: float = 0.0
    can_fire: bool = True


@dataclass(frozen=True)
class LevelDef:
    number: int
    name: str
    theme: str
    quota: int
    scroll_speed: float
    ufo_warning_ticks: int
    ufo_volley_count: int
    ufo_bolt_speed: float
    ufo_cooldown_ticks: int
    houses: tuple[HouseSpec, ...]
    ufo_spawns: tuple[UfoSpawn, ...]


@dataclass
class Controls:
    left: bool = False
    right: bool = False
    up: bool = False
    down: bool = False
    drop: bool = False
    fire: bool = False
    enter: bool = False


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
    mode: str = MODE_TITLE
    tick: int = 0
    level_index: int = 0
    score: int = 0
    lives: int = START_LIVES
    total_deliveries: int = 0
    total_chimneys: int = 0
    total_ufos: int = 0

    # Per-level state
    distance: float = 0.0
    prev_distance: float = 0.0
    next_ufo_index: int = 0
    spawns_closed: bool = False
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

    # End state details
    game_over_reason: str = ""
    missed_actual: int = 0
    missed_required: int = 0

    def current_level(self) -> LevelDef:
        return LEVELS[self.level_index]


# ---------------------------------------------------------------------------
# Authored three-neighborhood campaign data
# ---------------------------------------------------------------------------


def _build_levels() -> tuple[LevelDef, ...]:
    # Level 1: Tinsel Lane — 12 detached cottages, quota 8.
    # First cottage sits alone with open sky; single straight-flying saucers follow.
    l1_houses = tuple(
        HouseSpec(route_x=176.0 + i * 62.0, y=88.0, variant=0) for i in range(12)
    )
    l1_ufos = (
        UfoSpawn(spawn_distance=150.0, y=28.0, speed_x=1.1, can_fire=True),
        UfoSpawn(spawn_distance=245.0, y=46.0, speed_x=1.1, can_fire=True),
        UfoSpawn(spawn_distance=340.0, y=24.0, speed_x=1.15, can_fire=True),
        UfoSpawn(spawn_distance=435.0, y=50.0, speed_x=1.15, can_fire=True),
        UfoSpawn(spawn_distance=530.0, y=30.0, speed_x=1.2, can_fire=True),
        UfoSpawn(spawn_distance=625.0, y=48.0, speed_x=1.2, can_fire=True),
        UfoSpawn(spawn_distance=720.0, y=26.0, speed_x=1.2, can_fire=True),
    )

    # Level 2: Chimney Row — 15 staggered townhouses, quota 10.
    # Weaving saucers with faster warning and bolts.
    l2_heights = (
        88.0,
        82.0,
        86.0,
        80.0,
        88.0,
        84.0,
        80.0,
        86.0,
        82.0,
        88.0,
        80.0,
        84.0,
        88.0,
        82.0,
        84.0,
    )
    l2_houses = tuple(
        HouseSpec(route_x=176.0 + i * 58.0, y=l2_heights[i], variant=1)
        for i in range(15)
    )
    l2_ufos = (
        UfoSpawn(
            spawn_distance=115.0,
            y=36.0,
            speed_x=1.2,
            pattern="weave",
            weave_amp=10.0,
            weave_freq=0.08,
            weave_phase=0.0,
            can_fire=True,
        ),
        UfoSpawn(
            spawn_distance=215.0,
            y=46.0,
            speed_x=1.25,
            pattern="weave",
            weave_amp=11.0,
            weave_freq=0.09,
            weave_phase=1.2,
            can_fire=True,
        ),
        UfoSpawn(
            spawn_distance=315.0,
            y=32.0,
            speed_x=1.25,
            pattern="weave",
            weave_amp=10.0,
            weave_freq=0.08,
            weave_phase=2.4,
            can_fire=True,
        ),
        UfoSpawn(
            spawn_distance=415.0,
            y=48.0,
            speed_x=1.3,
            pattern="weave",
            weave_amp=12.0,
            weave_freq=0.09,
            weave_phase=0.6,
            can_fire=True,
        ),
        UfoSpawn(
            spawn_distance=515.0,
            y=34.0,
            speed_x=1.3,
            pattern="weave",
            weave_amp=11.0,
            weave_freq=0.08,
            weave_phase=1.8,
            can_fire=True,
        ),
        UfoSpawn(
            spawn_distance=615.0,
            y=46.0,
            speed_x=1.3,
            pattern="weave",
            weave_amp=10.0,
            weave_freq=0.09,
            weave_phase=3.0,
            can_fire=True,
        ),
        UfoSpawn(
            spawn_distance=715.0,
            y=34.0,
            speed_x=1.35,
            pattern="weave",
            weave_amp=11.0,
            weave_freq=0.09,
            weave_phase=0.4,
            can_fire=True,
        ),
        UfoSpawn(
            spawn_distance=815.0,
            y=44.0,
            speed_x=1.35,
            pattern="weave",
            weave_amp=10.0,
            weave_freq=0.08,
            weave_phase=2.0,
            can_fire=True,
        ),
        UfoSpawn(
            spawn_distance=905.0,
            y=36.0,
            speed_x=1.35,
            pattern="weave",
            weave_amp=10.0,
            weave_freq=0.09,
            weave_phase=1.0,
            can_fire=True,
        ),
    )

    # Level 3: Midnight Heights — 18 narrow tower blocks, quota 12.
    # Staggered pairs at distinct heights; one shooter per pair fires a 2-bolt volley.
    l3_heights = (
        86.0,
        80.0,
        84.0,
        78.0,
        88.0,
        82.0,
        78.0,
        86.0,
        80.0,
        84.0,
        78.0,
        88.0,
        82.0,
        78.0,
        86.0,
        80.0,
        84.0,
        82.0,
    )
    l3_houses = tuple(
        HouseSpec(route_x=176.0 + i * 54.0, y=l3_heights[i], variant=2)
        for i in range(18)
    )
    l3_pairs = (
        (110.0, 22.0, 52.0),
        (245.0, 50.0, 22.0),
        (380.0, 24.0, 54.0),
        (515.0, 48.0, 20.0),
        (650.0, 22.0, 52.0),
        (785.0, 50.0, 22.0),
        (920.0, 24.0, 52.0),
    )
    l3_ufos_list: list[UfoSpawn] = []
    for dist, shooter_y, escort_y in l3_pairs:
        l3_ufos_list.append(
            UfoSpawn(
                spawn_distance=dist,
                y=shooter_y,
                speed_x=1.3,
                pattern="straight",
                can_fire=True,
            )
        )
        l3_ufos_list.append(
            UfoSpawn(
                spawn_distance=dist + 30.0,
                y=escort_y,
                speed_x=1.3,
                pattern="straight",
                can_fire=False,
            )
        )

    return (
        LevelDef(
            number=1,
            name="TINSEL LANE",
            theme="cottage",
            quota=8,
            scroll_speed=1.0,
            ufo_warning_ticks=18,
            ufo_volley_count=1,
            ufo_bolt_speed=2.0,
            ufo_cooldown_ticks=60,
            houses=l1_houses,
            ufo_spawns=l1_ufos,
        ),
        LevelDef(
            number=2,
            name="CHIMNEY ROW",
            theme="townhouse",
            quota=10,
            scroll_speed=1.2,
            ufo_warning_ticks=12,
            ufo_volley_count=1,
            ufo_bolt_speed=3.0,
            ufo_cooldown_ticks=45,
            houses=l2_houses,
            ufo_spawns=l2_ufos,
        ),
        LevelDef(
            number=3,
            name="MIDNIGHT HEIGHTS",
            theme="tower",
            quota=12,
            scroll_speed=1.35,
            ufo_warning_ticks=12,
            ufo_volley_count=2,
            ufo_bolt_speed=3.0,
            ufo_cooldown_ticks=45,
            houses=l3_houses,
            ufo_spawns=tuple(l3_ufos_list),
        ),
    )


LEVELS: tuple[LevelDef, ...] = _build_levels()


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
    if t_enter <= t_exit and t_exit >= 0.0 and t_enter <= 1.0:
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
# Campaign & level lifecycle
# ---------------------------------------------------------------------------


def load_level(state: GameState, level_index: int) -> None:
    """Initialize a level while preserving campaign score and remaining lives."""
    state.level_index = level_index
    level = LEVELS[level_index]
    state.distance = 0.0
    state.prev_distance = 0.0
    state.next_ufo_index = 0
    state.spawns_closed = False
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


def start_new_campaign(state: GameState) -> None:
    """Reset campaign counters and launch Level 1 (Tinsel Lane)."""
    state.score = 0
    state.lives = START_LIVES
    state.total_deliveries = 0
    state.total_chimneys = 0
    state.total_ufos = 0
    state.game_over_reason = ""
    state.missed_actual = 0
    state.missed_required = 0
    load_level(state, 0)


# ---------------------------------------------------------------------------
# Core simulation step (pure Python, deterministic at 30 Hz)
# ---------------------------------------------------------------------------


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

            # Test chimney opening (priority 0)
            c0 = translate_rect(prof.chimney_opening, hx0, house.y)
            c1 = translate_rect(prof.chimney_opening, hx1, house.y)
            tc = sweep_aabb(g0, g1, c0, c1)
            if tc is not None:
                cand = (tc, 0, house, True)
                if best_hit is None or (cand[0], cand[1]) < (best_hit[0], best_hit[1]):
                    best_hit = cand

            # Test roof surface (priority 1)
            r0 = translate_rect(prof.roof_surface, hx0, house.y)
            r1 = translate_rect(prof.roof_surface, hx1, house.y)
            tr = sweep_aabb(g0, g1, r0, r1)
            if tr is not None:
                cand = (tr, 1, house, False)
                if best_hit is None or (cand[0], cand[1]) < (best_hit[0], best_hit[1]):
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
                    state.score += SCORE_CHIMNEY
                    state.level_chimneys += 1
                    state.total_chimneys += 1
                    prof = HOUSE_PROFILES[house.variant]
                    sx = house.route_x - state.distance + prof.spark_anchor[0]
                    sy = house.y + prof.spark_anchor[1]
                    state.effects.append(Effect(kind="spark", cx=sx, cy=sy, age=0))
                    events.append("chimney_delivery")
                else:
                    state.score += SCORE_ROOF
                    events.append("roof_delivery")
        elif gift.y > SCREEN_H + 8:
            gift.alive = False


def _resolve_lasers(state: GameState, events: list[str]) -> None:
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
            state.score += SCORE_UFO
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
        elif ufo.fire_phase == "warning" or ufo.fire_phase == "volley_gap":
            ufo.fire_timer -= 1
            ufo.warning_elapsed += 1
            if ufo.fire_timer <= 0:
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
                if ufo.shots_left > 0:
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
    state.lasers = [l for l in state.lasers if l.alive]
    state.ufos = [u for u in state.ufos if u.alive and (u.x + SAUCER_W) > -8]
    state.bolts = [b for b in state.bolts if b.alive]


def _check_route_completion(
    state: GameState, level: LevelDef, events: list[str]
) -> None:
    if not state.houses:
        final_left_screen = True
    else:
        last_x = max(h.route_x for h in state.houses)
        final_left_screen = (last_x + HOUSE_W - state.distance) <= 0.0

    if final_left_screen:
        state.spawns_closed = True
        if not state.gifts:
            if state.level_deliveries >= level.quota:
                if state.level_index < len(LEVELS) - 1:
                    state.mode = MODE_LEVEL_CLEAR
                    events.append("level_clear")
                else:
                    state.mode = MODE_VICTORY
                    events.append("victory")
            else:
                state.mode = MODE_GAME_OVER
                state.game_over_reason = "missed_quota"
                state.missed_actual = state.level_deliveries
                state.missed_required = level.quota
                events.append("game_over")


def step_game(state: GameState, controls: Controls) -> list[str]:
    """Advance the simulation by one 30 Hz tick and return emitted audio events."""
    state.tick += 1
    events: list[str] = []

    if state.mode == MODE_TITLE:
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
                state.sleigh.x = RESPAWN_X
                state.sleigh.y = RESPAWN_Y
                state.sleigh.prev_x = RESPAWN_X
                state.sleigh.prev_y = RESPAWN_Y
                state.sleigh.invuln_ticks = INVULN_TICKS
                state.mode = MODE_PLAYING
            else:
                state.mode = MODE_GAME_OVER
                state.game_over_reason = "out_of_lives"
                events.append("game_over")
        return events

    # --- MODE_PLAYING ---
    level = state.current_level()

    # Advance existing effects (newly spawned effects this tick stay at age 0)
    _advance_effects(state)

    if state.level_banner_ticks > 0:
        state.level_banner_ticks -= 1

    # 1. Advance route & spawn scheduled UFOs
    state.prev_distance = state.distance
    state.distance += level.scroll_speed
    _spawn_scheduled_ufos(state, level)

    # 2. Move Santa within visible flight area
    sleigh = state.sleigh
    sleigh.prev_x = sleigh.x
    sleigh.prev_y = sleigh.y
    dx = (1.0 if controls.right else 0.0) - (1.0 if controls.left else 0.0)
    dy = (1.0 if controls.down else 0.0) - (1.0 if controls.up else 0.0)
    sleigh.x = max(
        2.0, min(float(SCREEN_W - SANTA_W - 2), sleigh.x + dx * PLAYER_SPEED_X)
    )
    sleigh.y = max(
        float(HUD_H + 1), min(float(SCREEN_H - SANTA_H), sleigh.y + dy * PLAYER_SPEED_Y)
    )

    # 3. Spawn gift and/or nose laser independently
    if controls.drop:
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
        gift.y += GIFT_SPEED_Y

    for laser in state.lasers:
        laser.prev_x = laser.x
        laser.prev_y = laser.y
        laser.x += LASER_SPEED_X

    for ufo in state.ufos:
        ufo.prev_x = ufo.x
        ufo.prev_y = ufo.y
        ufo.age += 1
        ufo.x -= ufo.speed_x
        if ufo.pattern == "weave":
            ufo.y = ufo.base_y + ufo.weave_amp * math.sin(
                ufo.weave_phase + ufo.age * ufo.weave_freq
            )
            ufo.y = max(float(HUD_H + 3), min(68.0, ufo.y))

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

    # 8. Decrement flashing protection timer
    if state.sleigh.invuln_ticks > 0:
        state.sleigh.invuln_ticks -= 1

    # 9. Resolve route completion once final house exits and airborne gifts finish
    _check_route_completion(state, level, events)
    return events


# ---------------------------------------------------------------------------
# Audio dispatch (channels 0-3 per docs/architecture/README.md)
# ---------------------------------------------------------------------------


def load_pcm_audio() -> None:
    """Load packaged WAV/OGG assets into sound slots 0..5 once at startup."""
    for slot, rel_path in PCM_ASSETS.items():
        pyxel.sounds[slot].pcm(rel_path)


def dispatch_audio(events: list[str], audio_ready: bool) -> None:
    """Play prioritized audio cues on Pyxel's 4 channels."""
    if not audio_ready or not events:
        return

    # State-entry music & fanfares (stop route loop before ending/clear phrases)
    if "victory" in events:
        pyxel.stop()
        pyxel.playm(MSC_VICTORY, loop=False)
        return
    if "level_clear" in events:
        pyxel.stop()
        pyxel.playm(MSC_LEVEL_CLEAR, loop=False)
        return
    if "game_over" in events:
        pyxel.stop()
        pyxel.playm(MSC_GAME_OVER, loop=False)
        return
    if "start_music" in events:
        pyxel.stop()
        pyxel.play(0, SND_MUSIC, loop=True)

    # Channel 1: UFO incoming fire warning chirp
    if "ufo_warning" in events:
        pyxel.play(1, SND_UFO_WARN)

    # Channel 2: Crash > UFO explosion > Laser shot
    if "sleigh_crash" in events:
        pyxel.play(2, SND_SLEIGH_CRASH)
    elif "ufo_explosion" in events:
        pyxel.play(2, SND_UFO_EXPLOSION)
    elif "laser_fire" in events:
        pyxel.play(2, SND_LASER)

    # Channel 3: Chimney bonus > Roof delivery > Gift drop
    if "chimney_delivery" in events:
        pyxel.play(3, SND_CHIMNEY)
    elif "roof_delivery" in events:
        pyxel.play(3, SND_ROOF)
    elif "gift_drop" in events:
        pyxel.play(3, SND_DROP)


# ---------------------------------------------------------------------------
# Pure deterministic rendering (calling draw twice yields identical pixels)
# ---------------------------------------------------------------------------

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
    # Darkest night sky across the playfield; distant scenery sits in subdued blue (5)
    pyxel.cls(1)

    # Dim twinkling stars (stay calm where gifts fall)
    for idx, (sx, sy, col) in enumerate(STARS):
        px = int((sx - scroll * 0.08) % SCREEN_W)
        if (tick // 12 + idx) % 5 == 0:
            pyxel.pset(px, sy, 12 if col == 7 else 5)
        else:
            pyxel.pset(px, sy, col)

    # Crescent moon tucked cleanly in upper sky corner
    moon_x = 144 if theme != "tower" else 20
    moon_y = 20
    pyxel.circ(moon_x, moon_y, 6, 7)
    pyxel.circ(moon_x + 2, moon_y - 1, 5, 1)

    if theme == "cottage":
        # Tinsel Lane: gentle distant snow hills, evergreens, and village silhouettes
        far = int(scroll * 0.2) % 80
        for base in range(-far, SCREEN_W + 80, 80):
            pyxel.elli(base - 10, 88, 56, 36, 5)
            pyxel.elli(base + 30, 92, 60, 34, 5)
            # Distant pine trees sitting on the hills
            pyxel.tri(base + 14, 76, base + 9, 92, base + 19, 92, 5)
            pyxel.tri(base + 24, 80, base + 20, 93, base + 28, 93, 5)
            # Distant cozy cottage silhouette with one dim warm window
            pyxel.rect(base + 50, 86, 12, 12, 5)
            pyxel.tri(base + 48, 86, base + 56, 80, base + 64, 86, 5)
            pyxel.line(base + 49, 85, base + 56, 80, 12)
            pyxel.line(base + 56, 80, base + 63, 85, 12)
            pyxel.pset(base + 55, 90, 9)
    elif theme == "townhouse":
        # Chimney Row: staggered urban skyline with iconic water towers in subdued blue
        far = int(scroll * 0.25) % 96
        for base in range(-far, SCREEN_W + 96, 96):
            pyxel.rect(base + 4, 68, 22, 46, 5)
            pyxel.rect(base + 28, 60, 20, 54, 5)
            pyxel.rect(base + 52, 72, 26, 42, 5)
            pyxel.rect(base + 80, 64, 14, 50, 5)
            # Subtle snow ledges on distant roofs
            pyxel.line(base + 4, 68, base + 25, 68, 12)
            pyxel.line(base + 28, 60, base + 47, 60, 12)
            pyxel.line(base + 52, 72, base + 77, 72, 12)
            pyxel.line(base + 80, 64, base + 93, 64, 12)
            # Iconic wooden water tower on tall rooftop
            wt_x = base + 33
            pyxel.line(wt_x + 2, 60, wt_x + 3, 54, 5)
            pyxel.line(wt_x + 8, 60, wt_x + 7, 54, 5)
            pyxel.line(wt_x + 2, 57, wt_x + 8, 57, 12)
            pyxel.rect(wt_x, 47, 11, 7, 5)
            pyxel.line(wt_x, 50, wt_x + 10, 50, 1)
            pyxel.tri(wt_x - 1, 47, wt_x + 5, 42, wt_x + 11, 47, 5)
            pyxel.line(wt_x, 46, wt_x + 5, 42, 12)
            pyxel.line(wt_x + 5, 42, wt_x + 10, 46, 12)
            # Dim distant townhouse windows
            pyxel.pset(base + 10, 74, 9)
            pyxel.pset(base + 18, 78, 1)
            pyxel.pset(base + 36, 68, 9)
            pyxel.pset(base + 62, 78, 9)
            pyxel.pset(base + 85, 72, 1)
    else:
        # Midnight Heights: snowy skyscraper skyline + grand clock face above skyline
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
            # Dim distant spire windows
            for wy in (56, 64, 72):
                pyxel.pset(base + 30, wy, 1)
                pyxel.pset(base + 38, wy, 1)
                pyxel.pset(base + 80, wy + 4, 1)

        # Grand midnight clock tower & glowing clock face above the skyline
        cx, cy = 128, 36
        pyxel.rect(cx - 11, cy - 10, 23, 88, 5)
        pyxel.rectb(cx - 11, cy - 10, 23, 88, 1)
        pyxel.tri(cx - 12, cy - 10, cx, cy - 22, cx + 12, cy - 10, 5)
        pyxel.line(cx - 12, cy - 10, cx, cy - 22, 12)
        pyxel.line(cx, cy - 22, cx + 12, cy - 10, 12)
        pyxel.circ(cx, cy, 8, 6)
        pyxel.circ(cx, cy, 7, 7)
        pyxel.circb(cx, cy, 8, 12)
        # Clock ticks at 12, 3, 6, 9
        pyxel.pset(cx, cy - 6, 1)
        pyxel.pset(cx + 6, cy, 1)
        pyxel.pset(cx, cy + 6, 1)
        pyxel.pset(cx - 6, cy, 1)
        # Hands pointing just before midnight (11:55)
        pyxel.line(cx, cy, cx, cy - 5, 1)
        pyxel.line(cx, cy, cx - 3, cy - 4, 8)

    # Snowy street ground bed along the very bottom
    pyxel.rect(0, 114, SCREEN_W, 6, 6)
    pyxel.line(0, 114, SCREEN_W - 1, 114, 7)

    # Light falling snow particles (kept subtle)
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
        # Extend lower foundation neatly down to street snow if house is elevated
        bottom = sy + HOUSE_H
        if bottom < 115:
            wall_x, wall_w = ((4, 24), (5, 22), (8, 16))[house.variant]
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
    pyxel.rect(0, 0, SCREEN_W, HUD_H, 1)
    pyxel.line(0, HUD_H - 1, SCREEN_W - 1, HUD_H - 1, 5)

    pyxel.text(3, 2, f"L{level.number}", 7)

    quota_col = 11 if state.level_deliveries >= level.quota else 10
    pyxel.text(16, 2, f"G:{state.level_deliveries}/{level.quota}", quota_col)

    pyxel.text(64, 2, f"SCR {state.score:05d}", 7)

    # Remaining lives as cranberry heart pips on the right
    pyxel.text(122, 2, "LV", 6)
    for i in range(START_LIVES):
        lx = 133 + i * 8
        col = 8 if i < state.lives else 5
        pyxel.rect(lx, 3, 5, 4, col)
        pyxel.pset(lx + 1, 2, col)
        pyxel.pset(lx + 3, 2, col)
        pyxel.pset(lx + 2, 7, col)
        if i < state.lives:
            pyxel.pset(lx + 1, 3, 14)


def _draw_center_text(y: int, text: str, col: int, shadow: int | None = None) -> None:
    x = (SCREEN_W - len(text) * 4) // 2
    if shadow is not None:
        pyxel.text(x + 1, y + 1, text, shadow)
    pyxel.text(x, y, text, col)


def _draw_title(state: GameState) -> None:
    _draw_sky_and_scenery("cottage", state.tick * 0.5, state.tick)
    # Show cozy cottages along the bottom
    for idx in range(3):
        hx = 12 + idx * 52
        prof = HOUSE_PROFILES[idx]
        pyxel.blt(hx, 84, 1, prof.u, prof.v, HOUSE_W, HOUSE_H, 0)
        for wx, wy, ww, wh in prof.windows:
            pyxel.rect(hx + wx, 84 + wy, ww, wh, 10)

    # Animated sleigh and hovering UFO across upper sky
    sleigh_frame = (state.tick // 6) % 2
    bob = round(math.sin(state.tick * 0.12) * 2)
    pyxel.blt(22, 42 + bob, 0, sleigh_frame * SANTA_W, 0, SANTA_W, SANTA_H, 0)
    # Brief glint from Rudolph's nose
    pyxel.line(54, 48 + bob, 66, 48 + bob, 8)
    pyxel.line(55, 48 + bob, 64, 48 + bob, 7)

    ufo_frame = (state.tick // 5) % 2
    ufo_bob = round(math.cos(state.tick * 0.15) * 2)
    pyxel.blt(118, 44 + ufo_bob, 0, ufo_frame * SAUCER_W, 16, SAUCER_W, SAUCER_H, 0)

    # Title plaque
    _draw_center_text(10, "SANTA VS ALIENS", 10, shadow=8)
    _draw_center_text(22, "DELIVER GIFTS IN 3 TOWNS!", 7, shadow=1)
    _draw_center_text(30, "MEET EACH QUOTA TO WIN", 6, shadow=1)

    # Controls box
    pyxel.rect(10, 62, 140, 22, 1)
    pyxel.rectb(10, 62, 140, 22, 6)
    _draw_center_text(66, "ARROWS:FLY  Z:GIFT  X:LASER", 7)
    if (state.tick // 12) % 2 == 0:
        _draw_center_text(75, "PRESS ENTER TO START", 10)
    else:
        _draw_center_text(75, "PRESS ENTER TO START", 7)


def _draw_playfield(state: GameState) -> None:
    level = state.current_level()
    _draw_sky_and_scenery(level.theme, state.distance, state.tick)
    _draw_houses(state)

    # Falling gifts
    g_frame = (state.tick // 5) % 2
    for gift in state.gifts:
        gx = round(gift.x) - 4
        gy = round(gift.y) - 4
        pyxel.blt(gx, gy, 0, g_frame * 8, 24, 8, 8, 0)

    # Nose lasers (thin bright beam keeping roofs and saucers readable)
    for laser in state.lasers:
        lx = round(laser.x)
        ly = round(laser.y)
        pyxel.line(lx, ly - 1, lx + int(LASER_W) - 2, ly - 1, 8)
        pyxel.line(lx, ly + 1, lx + int(LASER_W) - 2, ly + 1, 8)
        pyxel.line(lx, ly, lx + int(LASER_W) - 1, ly, 7)

    # Hostile bolts
    b_frame = (state.tick // 3) % 2
    for bolt in state.bolts:
        bx = round(bolt.x) - 4
        by = round(bolt.y) - 4
        pyxel.blt(bx, by, 0, b_frame * 8, 80, 8, 8, 0)

    # Saucers (charging strip during warning / volley gap, normal strip otherwise)
    for ufo in state.ufos:
        ux = round(ufo.x)
        uy = round(ufo.y)
        if ufo.fire_phase in ("warning", "volley_gap"):
            cel = (ufo.warning_elapsed // CHARGE_CEL_PERIOD) % 2
            pyxel.blt(ux, uy, 0, cel * SAUCER_W, 88, SAUCER_W, SAUCER_H, 0)
        else:
            cel = (state.tick // 6) % 2
            pyxel.blt(ux, uy, 0, cel * SAUCER_W, 16, SAUCER_W, SAUCER_H, 0)

    # Santa's sleigh (hidden while dying; flashes cleanly during protected respawn)
    if state.mode == MODE_PLAYING:
        sleigh = state.sleigh
        show_sleigh = True
        if sleigh.invuln_ticks > 0:
            show_sleigh = (sleigh.invuln_ticks // 3) % 2 == 0
        if show_sleigh:
            sx = round(sleigh.x)
            sy = round(sleigh.y)
            s_frame = (state.tick // 5) % 2
            pyxel.blt(sx, sy, 0, s_frame * SANTA_W, 0, SANTA_W, SANTA_H, 0)
            if sleigh.invuln_ticks > 0:
                # Subtle ice-blue shield shimmer around sleigh when protected
                pyxel.rectb(sx, sy, SANTA_W, SANTA_H, 6)

    # Explosions, fragments, and chimney sparks over actors
    _draw_effects(state)

    # Brief neighborhood entry banner
    if state.mode == MODE_PLAYING and state.level_banner_ticks > 0:
        pyxel.rect(20, 18, 120, 14, 1)
        pyxel.rectb(20, 18, 120, 14, 10)
        _draw_center_text(22, f"L{level.number}: {level.name}", 7)

    # HUD always on top
    _draw_hud(state)


def _draw_summary_screen(state: GameState) -> None:
    level = state.current_level()
    _draw_sky_and_scenery(level.theme, state.distance, state.tick)

    pyxel.rect(10, 14, 140, 92, 1)
    border = 11 if state.mode in (MODE_LEVEL_CLEAR, MODE_VICTORY) else 8
    pyxel.rectb(10, 14, 140, 92, border)

    if state.mode == MODE_LEVEL_CLEAR:
        _draw_center_text(20, f"{level.name} CLEAR!", 11, shadow=0)
        _draw_center_text(32, f"DELIVERED: {state.level_deliveries}/{level.quota}", 7)
        _draw_center_text(42, f"CHIMNEY BONUS: {state.level_chimneys}", 10)
        _draw_center_text(52, f"UFOS DOWN: {state.level_ufos}", 6)
        _draw_center_text(64, f"SCORE: {state.score}", 7)
        _draw_center_text(74, f"LIVES LEFT: {state.lives}", 14)
        next_name = LEVELS[state.level_index + 1].name
        _draw_center_text(86, f"NEXT: {next_name}", 10)
        _draw_center_text(96, "ENTER: CONTINUE", 7)
    elif state.mode == MODE_VICTORY:
        _draw_center_text(20, "CHRISTMAS SAVED!", 10, shadow=8)
        _draw_center_text(30, "ALL 3 TOWNS DELIVERED!", 11)
        _draw_center_text(44, f"FINAL SCORE: {state.score}", 7)
        _draw_center_text(54, f"DELIVERIES: {state.total_deliveries}", 7)
        _draw_center_text(64, f"CHIMNEY BONUS: {state.total_chimneys}", 10)
        _draw_center_text(74, f"UFOS DESTROYED: {state.total_ufos}", 6)
        _draw_center_text(92, "ENTER: PLAY AGAIN", 10)
    else:
        _draw_center_text(20, "GAME OVER", 8, shadow=0)
        if state.game_over_reason == "missed_quota":
            _draw_center_text(
                30,
                f"DELIVERIES SHORT ({state.missed_actual}/{state.missed_required})",
                10,
            )
        else:
            _draw_center_text(30, "OUT OF LIVES", 14)
        _draw_center_text(46, f"FINAL SCORE: {state.score}", 7)
        _draw_center_text(56, f"DELIVERIES: {state.total_deliveries}", 7)
        _draw_center_text(66, f"CHIMNEY BONUS: {state.total_chimneys}", 10)
        _draw_center_text(76, f"UFOS DESTROYED: {state.total_ufos}", 6)
        _draw_center_text(92, "ENTER: RESTART", 7)


def draw_game(state: GameState) -> None:
    """Pure renderer for any GameState."""
    if state.mode == MODE_TITLE:
        _draw_title(state)
    elif state.mode in (MODE_PLAYING, MODE_DYING):
        _draw_playfield(state)
    else:
        _draw_summary_screen(state)


# ---------------------------------------------------------------------------
# Pyxel runtime wiring
# ---------------------------------------------------------------------------

GAME = GameState()
AUDIO_READY = False


def read_controls() -> Controls:
    return Controls(
        left=pyxel.btn(pyxel.KEY_LEFT),
        right=pyxel.btn(pyxel.KEY_RIGHT),
        up=pyxel.btn(pyxel.KEY_UP),
        down=pyxel.btn(pyxel.KEY_DOWN),
        drop=pyxel.btnp(pyxel.KEY_Z),
        fire=pyxel.btnp(pyxel.KEY_X),
        enter=pyxel.btnp(pyxel.KEY_RETURN) or pyxel.btnp(pyxel.KEY_KP_ENTER),
    )


def update() -> None:
    events = step_game(GAME, read_controls())
    dispatch_audio(events, AUDIO_READY)


def draw() -> None:
    draw_game(GAME)


def main() -> None:
    global AUDIO_READY
    pyxel.init(SCREEN_W, SCREEN_H, title="Santa vs Aliens", fps=FPS)
    pyxel.load("my_resource.pyxres")
    load_pcm_audio()
    AUDIO_READY = True
    pyxel.run(update, draw)


if __name__ == "__main__":
    main()
