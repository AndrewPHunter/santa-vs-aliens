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

# Modes
MODE_TITLE = "title"
MODE_PLAYING = "playing"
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
        pyxel.KEY_LSHIFT: "SHIFT",
        pyxel.KEY_RSHIFT: "SHIFT",
        pyxel.KEY_SHIFT: "SHIFT",
        pyxel.KEY_LCTRL: "CTRL",
        pyxel.KEY_RCTRL: "CTRL",
        pyxel.KEY_CTRL: "CTRL",
        pyxel.KEY_LALT: "ALT",
        pyxel.KEY_RALT: "ALT",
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


def key_label(key_code: int) -> str:
    """Return a concise uppercase display label for a Pyxel key constant."""
    if key_code in KEY_NAMES:
        return KEY_NAMES[key_code]
    for attr in dir(pyxel):
        if attr.startswith("KEY_") and getattr(pyxel, attr) == key_code:
            return attr[4:]
    return "KEY"


def move_hint_label(settings: Settings) -> str:
    """Summarize the four directional bindings cleanly for the title HUD."""
    dirs = (settings.key_left, settings.key_right, settings.key_up, settings.key_down)
    if dirs == (pyxel.KEY_LEFT, pyxel.KEY_RIGHT, pyxel.KEY_UP, pyxel.KEY_DOWN):
        return "ARROWS"
    if dirs == (pyxel.KEY_A, pyxel.KEY_D, pyxel.KEY_W, pyxel.KEY_S):
        return "WASD"
    return (
        f"{key_label(settings.key_up)}"
        f"{key_label(settings.key_left)}"
        f"{key_label(settings.key_down)}"
        f"{key_label(settings.key_right)}"
    )


def controls_hint_text(settings: Settings) -> str:
    """Build the on-screen flight control hint directly from active bindings."""
    move = move_hint_label(settings)
    drop = key_label(settings.key_drop)
    fire = key_label(settings.key_fire)
    wide = f"{move}:FLY  {drop}:GIFT  {fire}:LASER"
    if len(wide) <= 35:
        return wide
    return f"{move}:FLY {drop}:GIFT {fire}:LASER"


def start_prompt_text(settings: Settings, verb: str = "TO START") -> str:
    """Build a start/continue/restart prompt derived from key_start."""
    start = key_label(settings.key_start)
    if verb.startswith("TO "):
        return f"PRESS {start} {verb}"
    return f"{start}: {verb}"
