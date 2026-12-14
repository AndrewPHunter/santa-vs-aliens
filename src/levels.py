"""House geometry profiles (matching Bank 1 art) and authored campaign routes."""

from __future__ import annotations

from dataclasses import dataclass

from settings import Settings

HOUSE_W = 32
HOUSE_H = 32


@dataclass(frozen=True)
class Rect:
    x: float
    y: float
    w: float
    h: float


@dataclass(frozen=True)
class HouseProfile:
    """Visual and collision profile local to a 32x32 Bank 1 house sprite."""

    name: str
    u: int
    v: int
    chimney_opening: Rect
    chimney_solid: Rect
    roof_surfaces: tuple[Rect, ...]
    solid_rects: tuple[Rect, ...]
    windows: tuple[tuple[int, int, int, int], ...]
    spark_anchor: tuple[int, int]
    wall_span: tuple[int, int]

    @property
    def max_delivery_x(self) -> float:
        right = self.chimney_opening.x + self.chimney_opening.w
        for rect in self.roof_surfaces:
            right = max(right, rect.x + rect.w)
        return right


# Every roof surface and chimney opening matches the non-transparent painted
# pixels in src/my_resource.pyxres Bank 1.
HOUSE_PROFILES: tuple[HouseProfile, ...] = (
    # Variant 0: Tinsel Lane — Broad Detached Cottage (pitched snowy roof)
    HouseProfile(
        name="cottage",
        u=0,
        v=0,
        # Dark open mouth between snow rim tufts at x=21 and x=27
        chimney_opening=Rect(22, 8, 5, 2),
        chimney_solid=Rect(21, 8, 7, 8),
        # Stepped profile matching each painted snow roof row (rows 11..18)
        roof_surfaces=(
            Rect(11, 11, 10, 1),
            Rect(10, 12, 12, 1),
            Rect(9, 13, 14, 1),
            Rect(7, 14, 18, 1),
            Rect(6, 15, 20, 1),
            Rect(4, 16, 24, 1),
            Rect(2, 17, 28, 1),
            Rect(1, 18, 30, 1),
        ),
        solid_rects=(
            Rect(21, 8, 7, 8),
            Rect(11, 11, 10, 2),
            Rect(8, 13, 16, 3),
            Rect(4, 16, 24, 16),
        ),
        windows=((10, 22, 6, 5),),
        spark_anchor=(24, 7),
        wall_span=(4, 24),
    ),
    # Variant 1: Chimney Row — Tall Townhouse (stepped mansard roof)
    HouseProfile(
        name="townhouse",
        u=32,
        v=0,
        # Dark open mouth between snow rim tufts at x=19 and x=24
        chimney_opening=Rect(20, 4, 4, 2),
        chimney_solid=Rect(19, 4, 6, 7),
        # Stepped mansard profile matching painted snow rows 9..13
        roof_surfaces=(
            Rect(6, 9, 20, 1),
            Rect(5, 10, 22, 1),
            Rect(4, 11, 24, 3),
        ),
        solid_rects=(
            Rect(19, 4, 6, 7),
            Rect(6, 9, 20, 2),
            Rect(5, 11, 22, 21),
        ),
        windows=((9, 17, 4, 4), (19, 17, 4, 4), (19, 26, 4, 3)),
        spark_anchor=(22, 3),
        wall_span=(5, 22),
    ),
    # Variant 2: Midnight Heights — Narrow Tower Block (flat snowy parapet)
    HouseProfile(
        name="tower",
        u=64,
        v=0,
        # Dark open mouth between snow rim tufts at x=13 and x=18
        chimney_opening=Rect(14, 2, 4, 2),
        chimney_solid=Rect(13, 2, 6, 7),
        # Flat snowy parapet matching painted rows 8..11
        roof_surfaces=(Rect(7, 8, 18, 4),),
        solid_rects=(
            Rect(13, 2, 6, 7),
            Rect(7, 8, 18, 4),
            Rect(8, 12, 16, 20),
        ),
        windows=((11, 15, 3, 2), (18, 15, 3, 2), (11, 22, 3, 2), (18, 22, 3, 2)),
        spark_anchor=(16, 1),
        wall_span=(8, 16),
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


def build_levels(settings: Settings) -> tuple[LevelDef, ...]:
    """Construct the three authored neighborhoods using active quota settings."""
    q1, q2, q3 = settings.level_quotas

    # Level 1: Tinsel Lane — 12 detached cottages.
    # First cottage sits alone with clear sky; saucers then patrol low, mid,
    # and high lanes so no fixed altitude can bypass combat.
    l1_houses = tuple(
        HouseSpec(route_x=176.0 + i * 62.0, y=88.0, variant=0) for i in range(12)
    )
    l1_ufos = (
        UfoSpawn(spawn_distance=155.0, y=64.0, speed_x=1.1, can_fire=True),
        UfoSpawn(spawn_distance=230.0, y=24.0, speed_x=1.1, can_fire=True),
        UfoSpawn(spawn_distance=300.0, y=46.0, speed_x=1.15, can_fire=True),
        UfoSpawn(spawn_distance=380.0, y=66.0, speed_x=1.15, can_fire=True),
        UfoSpawn(spawn_distance=460.0, y=26.0, speed_x=1.15, can_fire=True),
        UfoSpawn(spawn_distance=540.0, y=62.0, speed_x=1.2, can_fire=True),
        UfoSpawn(spawn_distance=620.0, y=38.0, speed_x=1.2, can_fire=True),
        UfoSpawn(spawn_distance=700.0, y=24.0, speed_x=1.2, can_fire=True),
        UfoSpawn(spawn_distance=775.0, y=64.0, speed_x=1.2, can_fire=True),
    )

    # Level 2: Chimney Row — 15 staggered townhouses (tall chimneys reach y=76).
    # Weaving saucers sweep low, mid, and high lanes with faster bolts.
    l2_heights = (
        86.0,
        74.0,
        84.0,
        72.0,
        88.0,
        76.0,
        72.0,
        86.0,
        74.0,
        88.0,
        72.0,
        82.0,
        86.0,
        74.0,
        82.0,
    )
    l2_houses = tuple(
        HouseSpec(route_x=176.0 + i * 58.0, y=l2_heights[i], variant=1)
        for i in range(15)
    )
    l2_ufos = (
        UfoSpawn(
            spawn_distance=105.0,
            y=54.0,
            speed_x=1.2,
            pattern="weave",
            weave_amp=14.0,
            weave_freq=0.08,
            weave_phase=0.4,
            can_fire=True,
        ),
        UfoSpawn(
            spawn_distance=195.0,
            y=30.0,
            speed_x=1.25,
            pattern="weave",
            weave_amp=12.0,
            weave_freq=0.09,
            weave_phase=1.4,
            can_fire=True,
        ),
        UfoSpawn(
            spawn_distance=285.0,
            y=56.0,
            speed_x=1.25,
            pattern="weave",
            weave_amp=12.0,
            weave_freq=0.08,
            weave_phase=2.2,
            can_fire=True,
        ),
        UfoSpawn(
            spawn_distance=375.0,
            y=28.0,
            speed_x=1.3,
            pattern="weave",
            weave_amp=12.0,
            weave_freq=0.09,
            weave_phase=0.6,
            can_fire=True,
        ),
        UfoSpawn(
            spawn_distance=465.0,
            y=52.0,
            speed_x=1.3,
            pattern="weave",
            weave_amp=14.0,
            weave_freq=0.08,
            weave_phase=1.8,
            can_fire=True,
        ),
        UfoSpawn(
            spawn_distance=555.0,
            y=36.0,
            speed_x=1.3,
            pattern="weave",
            weave_amp=14.0,
            weave_freq=0.09,
            weave_phase=3.0,
            can_fire=True,
        ),
        UfoSpawn(
            spawn_distance=645.0,
            y=56.0,
            speed_x=1.35,
            pattern="weave",
            weave_amp=12.0,
            weave_freq=0.09,
            weave_phase=0.2,
            can_fire=True,
        ),
        UfoSpawn(
            spawn_distance=735.0,
            y=28.0,
            speed_x=1.35,
            pattern="weave",
            weave_amp=12.0,
            weave_freq=0.08,
            weave_phase=2.0,
            can_fire=True,
        ),
        UfoSpawn(
            spawn_distance=825.0,
            y=48.0,
            speed_x=1.35,
            pattern="weave",
            weave_amp=14.0,
            weave_freq=0.09,
            weave_phase=1.0,
            can_fire=True,
        ),
        UfoSpawn(
            spawn_distance=910.0,
            y=30.0,
            speed_x=1.35,
            pattern="weave",
            weave_amp=12.0,
            weave_freq=0.08,
            weave_phase=2.6,
            can_fire=True,
        ),
    )

    # Level 3: Midnight Heights — 18 narrow tower blocks (tall towers reach y=72).
    # Staggered pairs span all three altitude lanes while leaving a clear corridor.
    l3_heights = (
        86.0,
        72.0,
        84.0,
        70.0,
        86.0,
        74.0,
        70.0,
        86.0,
        72.0,
        84.0,
        70.0,
        88.0,
        74.0,
        72.0,
        86.0,
        70.0,
        84.0,
        80.0,
    )
    l3_houses = tuple(
        HouseSpec(route_x=176.0 + i * 54.0, y=l3_heights[i], variant=2)
        for i in range(18)
    )
    l3_pairs = (
        (105.0, 62.0, 24.0),
        (230.0, 24.0, 56.0),
        (355.0, 44.0, 16.0),
        (480.0, 60.0, 22.0),
        (605.0, 22.0, 54.0),
        (730.0, 48.0, 18.0),
        (855.0, 24.0, 58.0),
        (980.0, 60.0, 26.0),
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
                spawn_distance=dist + 32.0,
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
            quota=max(1, min(q1, len(l1_houses))),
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
            quota=max(1, min(q2, len(l2_houses))),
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
            quota=max(1, min(q3, len(l3_houses))),
            scroll_speed=1.35,
            ufo_warning_ticks=12,
            ufo_volley_count=2,
            ufo_bolt_speed=3.0,
            ufo_cooldown_ticks=45,
            houses=l3_houses,
            ufo_spawns=tuple(l3_ufos_list),
        ),
    )
