"""Audio slot assignments, PCM loader, and prioritized 4-channel playback."""

from __future__ import annotations

import pyxel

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

_PAUSED_MUSIC_SEC = 0.0


def load_pcm_audio() -> None:
    """Load packaged WAV/OGG assets into sound slots 0..5 once at startup."""
    for slot, rel_path in PCM_ASSETS.items():
        pyxel.sounds[slot].pcm(rel_path)


def dispatch_audio(events: list[str], audio_ready: bool) -> None:
    """Play prioritized audio cues on Pyxel's 4 channels."""
    global _PAUSED_MUSIC_SEC
    if not audio_ready or not events:
        return

    if "pause_music" in events:
        pos = pyxel.play_pos(0)
        _PAUSED_MUSIC_SEC = pos[1] if pos is not None else 0.0
        pyxel.stop()
        return
    if "resume_music" in events:
        pyxel.play(0, SND_MUSIC, sec=_PAUSED_MUSIC_SEC, loop=True)
        return

    # State-entry music & fanfares (stop route loop before ending/clear phrases)
    if "victory" in events:
        _PAUSED_MUSIC_SEC = 0.0
        pyxel.stop()
        pyxel.playm(MSC_VICTORY, loop=False)
        return
    if "level_clear" in events:
        _PAUSED_MUSIC_SEC = 0.0
        pyxel.stop()
        pyxel.playm(MSC_LEVEL_CLEAR, loop=False)
        return
    if "game_over" in events:
        _PAUSED_MUSIC_SEC = 0.0
        pyxel.stop()
        pyxel.playm(MSC_GAME_OVER, loop=False)
        return
    if "start_music" in events:
        _PAUSED_MUSIC_SEC = 0.0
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

    # Channel 3: High-score save / Chimney bonus > Roof delivery > Gift drop
    if "high_score_saved" in events or "chimney_delivery" in events:
        pyxel.play(3, SND_CHIMNEY)
    elif "roof_delivery" in events:
        pyxel.play(3, SND_ROOF)
    elif "gift_drop" in events:
        pyxel.play(3, SND_DROP)
