"""Shared classroom-editable settings and dynamic key-label helpers."""

from __future__ import annotations

from dataclasses import dataclass

import pyxel

# Fixed display & timing contracts
SCREEN_W = 160
SCREEN_H = 120
FPS = 30
HUD_H = 11

PLAYER_START_X = 16.0
PLAYER_START_Y = 30.0
RESPAWN_X = 16.0
RESPAWN_Y = 24.0

LASER_W = 8.0
LASER_H = 3.0

SLEIGH_DEATH_TICKS = 23
UFO_EXPLOSION_TICKS = 10
CHIMNEY_SPARK_TICKS = 12
INVULN_TICKS = 60
VOLLEY_GAP_TICKS = 8
CHARGE_CEL_PERIOD = 3
# Upper bound (2 s at 30 Hz) to settle airborne gifts after the final roof exits.
# Normal gifts at 2.5 px/tick fall off screen in <= 41 ticks; stationary or
# upward-drifting gifts (GIFT_SPEED_Y <= 0) cannot stall route completion.
ROUTE_END_MAX_TICKS = 60

# Title controls panel fits 36 characters (144 px) inside a 152 px box.
TITLE_HINT_MAX_CHARS = 36

# Modes
MODE_TITLE = "title"
MODE_PLAYING = "playing"
MODE_PAUSED = "paused"
MODE_DYING = "dying"
MODE_LEVEL_CLEAR = "level_clear"
MODE_VICTORY = "victory"
MODE_GAME_OVER = "game_over"


@dataclass(frozen=True)
class Settings:
    """Single source of truth for student-editable controls and gameplay tuning."""

    # Key bindings
    key_left: int = pyxel.KEY_LEFT
    key_right: int = pyxel.KEY_RIGHT
    key_up: int = pyxel.KEY_UP
    key_down: int = pyxel.KEY_DOWN
    key_drop: int = pyxel.KEY_Z
    key_fire: int = pyxel.KEY_X
    key_pause: int = pyxel.KEY_P
    key_start: int = pyxel.KEY_RETURN

    # Flight & projectile tuning
    start_lives: int = 3
    player_speed_x: float = 2.0
    player_speed_y: float = 2.0
    gift_speed_y: float = 2.5
    laser_speed_x: float = 6.0

    # Scoring
    score_roof: int = 100
    score_chimney: int = 150
    score_ufo: int = 25

    # Neighborhood delivery quotas (Tinsel Lane, Chimney Row, Midnight Heights)
    level_quotas: tuple[int, int, int] = (8, 10, 12)


def _build_key_names() -> dict[int, str]:
    names: dict[int, str] = {
        pyxel.KEY_RETURN: "ENTER",
        pyxel.KEY_KP_ENTER: "ENTER",
        pyxel.KEY_SPACE: "SPACE",
        pyxel.KEY_TAB: "TAB",
        pyxel.KEY_BACKSPACE: "BKSP",
        pyxel.KEY_ESCAPE: "ESC",
        pyxel.KEY_UP: "UP",
        pyxel.KEY_DOWN: "DOWN",
        pyxel.KEY_LEFT: "LEFT",
        pyxel.KEY_RIGHT: "RIGHT",
        pyxel.KEY_LSHIFT: "LSHIFT",
        pyxel.KEY_RSHIFT: "RSHIFT",
        pyxel.KEY_SHIFT: "SHIFT",
        pyxel.KEY_LCTRL: "LCTRL",
        pyxel.KEY_RCTRL: "RCTRL",
        pyxel.KEY_CTRL: "CTRL",
        pyxel.KEY_LALT: "LALT",
        pyxel.KEY_RALT: "RALT",
        pyxel.KEY_ALT: "ALT",
        pyxel.KEY_COMMA: ",",
        pyxel.KEY_PERIOD: ".",
        pyxel.KEY_SLASH: "/",
        pyxel.KEY_SEMICOLON: ";",
        pyxel.KEY_MINUS: "-",
        pyxel.KEY_EQUALS: "=",
    }
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        code = getattr(pyxel, f"KEY_{ch}", None)
        if code is not None:
            names[code] = ch
    for ch in "0123456789":
        code = getattr(pyxel, f"KEY_{ch}", None)
        if code is not None:
            names[code] = ch
    return names


KEY_NAMES: dict[int, str] = _build_key_names()

COMPACT_KEY_NAMES: dict[str, str] = {
    "DOWN": "DN",
    "LEFT": "LT",
    "RIGHT": "RT",
    "SPACE": "SPC",
    "ENTER": "ENT",
    "LSHIFT": "LSHF",
    "RSHIFT": "RSHF",
    "SHIFT": "SHF",
    "LCTRL": "LCTL",
    "RCTRL": "RCTL",
    "CTRL": "CTL",
}


def key_label(key_code: int, *, compact: bool = False) -> str:
    """Return a concise uppercase display label for a Pyxel key constant."""
    label = KEY_NAMES.get(key_code)
    if label is None:
        label = "KEY"
        for attr in dir(pyxel):
            if attr.startswith("KEY_") and getattr(pyxel, attr) == key_code:
                label = attr[4:]
                break
    if compact:
        label = COMPACT_KEY_NAMES.get(label, label[:4])
    return label


def move_hint_line(settings: Settings) -> str:
    """Build a bounded, clearly separated flight-controls hint line."""
    dirs = (settings.key_left, settings.key_right, settings.key_up, settings.key_down)
    if dirs == (pyxel.KEY_LEFT, pyxel.KEY_RIGHT, pyxel.KEY_UP, pyxel.KEY_DOWN):
        return "FLY: ARROWS"
    if dirs == (pyxel.KEY_A, pyxel.KEY_D, pyxel.KEY_W, pyxel.KEY_S):
        return "FLY: WASD"

    full = (
        f"FLY U:{key_label(settings.key_up)} "
        f"D:{key_label(settings.key_down)} "
        f"L:{key_label(settings.key_left)} "
        f"R:{key_label(settings.key_right)}"
    )
    if len(full) <= TITLE_HINT_MAX_CHARS:
        return full

    short = (
        f"FLY U:{key_label(settings.key_up, compact=True)} "
        f"D:{key_label(settings.key_down, compact=True)} "
        f"L:{key_label(settings.key_left, compact=True)} "
        f"R:{key_label(settings.key_right, compact=True)}"
    )
    return short[:TITLE_HINT_MAX_CHARS]


def action_hint_line(settings: Settings) -> str:
    """Build a bounded gift/laser/pause controls hint line."""
    drop = key_label(settings.key_drop)
    fire = key_label(settings.key_fire)
    pause = key_label(settings.key_pause)

    wide = f"GIFT:{drop}  LASER:{fire}  PAUSE:{pause}"
    if len(wide) <= TITLE_HINT_MAX_CHARS:
        return wide
    tight = f"GIFT:{drop} LASER:{fire} PAUSE:{pause}"
    if len(tight) <= TITLE_HINT_MAX_CHARS:
        return tight
    c_drop = key_label(settings.key_drop, compact=True)
    c_fire = key_label(settings.key_fire, compact=True)
    c_pause = key_label(settings.key_pause, compact=True)
    compact = f"GIFT:{c_drop} LASER:{c_fire} PAUSE:{c_pause}"
    if len(compact) <= TITLE_HINT_MAX_CHARS:
        return compact
    return f"G:{c_drop} L:{c_fire} P:{c_pause}"[:TITLE_HINT_MAX_CHARS]


def controls_hint_lines(settings: Settings) -> tuple[str, str]:
    """Return the (movement, action) hint lines for the title controls panel."""
    return (move_hint_line(settings), action_hint_line(settings))


def start_prompt_text(settings: Settings, verb: str = "TO START") -> str:
    """Build a bounded start/continue/restart prompt derived from key_start."""
    start = key_label(settings.key_start)
    text = f"PRESS {start} {verb}" if verb.startswith("TO ") else f"{start}: {verb}"
    if len(text) <= TITLE_HINT_MAX_CHARS:
        return text
    c_start = key_label(settings.key_start, compact=True)
    text = f"PRESS {c_start} {verb}" if verb.startswith("TO ") else f"{c_start}: {verb}"
    return text[:TITLE_HINT_MAX_CHARS]


def pause_resume_text(settings: Settings) -> str:
    """Build a bounded resume prompt for the Pause modal."""
    pause = key_label(settings.key_pause)
    text = f"PRESS {pause} TO RESUME"
    if len(text) <= 22:
        return text
    c_pause = key_label(settings.key_pause, compact=True)
    return f"{c_pause}: RESUME"[:22]
