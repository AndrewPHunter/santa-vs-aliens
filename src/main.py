"""Santa vs Aliens — Student-editable entry point for desktop Pyxel & Code Maker."""

from __future__ import annotations

import pyxel

from audio import dispatch_audio, load_pcm_audio
from game import Controls, GameState, step_game
from highscores import ALPHABET, create_default_store
from render import draw_game
from settings import FPS, SCREEN_H, SCREEN_W, Settings

# ===========================================================================
# GAME SETTINGS — Edit controls and tuning here, then press Run!
# ===========================================================================

# Key bindings (changing a key updates both the controls and on-screen hints)
KEY_LEFT = pyxel.KEY_LEFT
KEY_RIGHT = pyxel.KEY_RIGHT
KEY_UP = pyxel.KEY_UP
KEY_DOWN = pyxel.KEY_DOWN
KEY_DROP = pyxel.KEY_Z  # Drop a present (e.g. try pyxel.KEY_SPACE or pyxel.KEY_C)
KEY_FIRE = pyxel.KEY_X  # Fire Rudolph's nose laser
KEY_PAUSE = pyxel.KEY_P  # Pause / resume flight
KEY_START = pyxel.KEY_RETURN  # Start / continue / restart

# Flight, projectiles, scoring, and neighborhood quotas
START_LIVES = 3
PLAYER_SPEED_X = 2.0
PLAYER_SPEED_Y = 2.0
GIFT_SPEED_Y = 2.5
LASER_SPEED_X = 6.0

SCORE_ROOF = 100
SCORE_CHIMNEY = 150
SCORE_UFO = 25

LEVEL_1_QUOTA = 8  # Tinsel Lane (12 houses)
LEVEL_2_QUOTA = 10  # Chimney Row (15 houses)
LEVEL_3_QUOTA = 12  # Midnight Heights (18 houses)

# ===========================================================================
# Runtime wiring (game rules live in game.py, levels.py, render.py, audio.py)
# ===========================================================================

SETTINGS = Settings(
    key_left=KEY_LEFT,
    key_right=KEY_RIGHT,
    key_up=KEY_UP,
    key_down=KEY_DOWN,
    key_drop=KEY_DROP,
    key_fire=KEY_FIRE,
    key_pause=KEY_PAUSE,
    key_start=KEY_START,
    start_lives=START_LIVES,
    player_speed_x=PLAYER_SPEED_X,
    player_speed_y=PLAYER_SPEED_Y,
    gift_speed_y=GIFT_SPEED_Y,
    laser_speed_x=LASER_SPEED_X,
    score_roof=SCORE_ROOF,
    score_chimney=SCORE_CHIMNEY,
    score_ufo=SCORE_UFO,
    level_quotas=(LEVEL_1_QUOTA, LEVEL_2_QUOTA, LEVEL_3_QUOTA),
)

GAME = GameState(settings=SETTINGS)
AUDIO_READY = False

_ALNUM_KEYS: tuple[tuple[int, str], ...] = tuple(
    (getattr(pyxel, f"KEY_{ch}"), ch) for ch in ALPHABET if hasattr(pyxel, f"KEY_{ch}")
)


def _read_typed_char() -> str:
    try:
        text = getattr(pyxel, "input_text", "")
    except AttributeError, RuntimeError:
        text = ""
    if isinstance(text, str) and text:
        for ch in text.upper():
            if ch in ALPHABET:
                return ch
    for code, ch in _ALNUM_KEYS:
        if pyxel.btnp(code):
            return ch
    return ""


def read_controls(settings: Settings = SETTINGS) -> Controls:
    start_pressed = pyxel.btnp(settings.key_start)
    if settings.key_start == pyxel.KEY_RETURN:
        start_pressed = start_pressed or pyxel.btnp(pyxel.KEY_KP_ENTER)
    return Controls(
        left=pyxel.btn(settings.key_left),
        right=pyxel.btn(settings.key_right),
        up=pyxel.btn(settings.key_up),
        down=pyxel.btn(settings.key_down),
        drop=pyxel.btnp(settings.key_drop),
        fire=pyxel.btnp(settings.key_fire),
        pause=pyxel.btnp(settings.key_pause),
        enter=start_pressed,
        scores=pyxel.btnp(pyxel.KEY_H),
        up_press=pyxel.btnp(pyxel.KEY_UP),
        down_press=pyxel.btnp(pyxel.KEY_DOWN),
        left_press=pyxel.btnp(pyxel.KEY_LEFT),
        right_press=pyxel.btnp(pyxel.KEY_RIGHT),
        typed_char=_read_typed_char(),
        backspace=pyxel.btnp(pyxel.KEY_BACKSPACE),
    )


def update() -> None:
    events = step_game(GAME, read_controls(GAME.settings))
    dispatch_audio(events, AUDIO_READY)


def draw() -> None:
    draw_game(GAME)


def main() -> None:
    global AUDIO_READY
    pyxel.init(SCREEN_W, SCREEN_H, title="Santa vs Aliens", fps=FPS)
    GAME.high_score_store = create_default_store()
    GAME.high_scores = GAME.high_score_store.load()
    pyxel.load("my_resource.pyxres")
    load_pcm_audio()
    AUDIO_READY = True
    pyxel.run(update, draw)


if __name__ == "__main__":
    main()
