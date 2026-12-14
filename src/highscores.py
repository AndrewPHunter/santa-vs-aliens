"""Persistent arcade high-score table for desktop Pyxel and Pyxel Code Maker."""

from __future__ import annotations

import json
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import pyxel

MAX_HIGH_SCORES = 5
INITIALS_LEN = 3
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
STORAGE_KEY = "santa_vs_aliens_highscores_v1"
APP_VENDOR = "GilbertSchools"
APP_NAME = "SantaVsAliens"


@dataclass(frozen=True)
class HighScoreEntry:
    initials: str
    score: int
    level: int = 1
    won: bool = False


class HighScoreBackend(Protocol):
    def load(self) -> list[HighScoreEntry]: ...

    def save(self, entries: list[HighScoreEntry]) -> None: ...


def sanitize_initials(raw: str) -> str:
    """Normalize player initials to 3 uppercase alphanumeric characters."""
    cleaned = "".join(ch for ch in raw.upper() if ch in ALPHABET)
    return (cleaned + "AAA")[:INITIALS_LEN]


def qualifies_for_high_score(score: int, entries: list[HighScoreEntry]) -> bool:
    """Return True if a positive score earns a place on the top-5 board."""
    if score <= 0:
        return False
    if len(entries) < MAX_HIGH_SCORES:
        return True
    return score > entries[-1].score


def insert_high_score(
    entries: list[HighScoreEntry],
    initials: str,
    score: int,
    level: int,
    won: bool,
) -> tuple[list[HighScoreEntry], int]:
    """Insert a new score in descending order and return (updated_list, rank)."""
    entry = HighScoreEntry(
        initials=sanitize_initials(initials),
        score=int(score),
        level=max(1, int(level)),
        won=bool(won),
    )
    updated = list(entries)
    rank = len(updated)
    for idx, existing in enumerate(updated):
        if entry.score > existing.score:
            rank = idx
            break
    updated.insert(rank, entry)
    updated = updated[:MAX_HIGH_SCORES]
    if rank >= MAX_HIGH_SCORES:
        rank = -1
    return updated, rank


def serialize_entries(entries: list[HighScoreEntry]) -> str:
    payload = [
        {
            "initials": sanitize_initials(e.initials),
            "score": int(e.score),
            "level": int(e.level),
            "won": bool(e.won),
        }
        for e in entries[:MAX_HIGH_SCORES]
    ]
    return json.dumps(payload)


def deserialize_entries(raw: str) -> list[HighScoreEntry]:
    try:
        data = json.loads(raw)
    except ValueError, TypeError:
        return []
    if not isinstance(data, list):
        return []
    parsed: list[HighScoreEntry] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        score = item.get("score")
        initials = item.get("initials")
        if not isinstance(score, int) or score <= 0 or not isinstance(initials, str):
            continue
        level = item.get("level", 1)
        won = item.get("won", False)
        parsed.append(
            HighScoreEntry(
                initials=sanitize_initials(initials),
                score=score,
                level=level if isinstance(level, int) and level >= 1 else 1,
                won=bool(won),
            )
        )
    parsed.sort(key=lambda e: e.score, reverse=True)
    return parsed[:MAX_HIGH_SCORES]


class MemoryHighScoreStore:
    """In-memory high-score backend for isolated tests and fallback use."""

    def __init__(self, initial: list[HighScoreEntry] | None = None) -> None:
        self._entries: list[HighScoreEntry] = list(initial or [])

    def load(self) -> list[HighScoreEntry]:
        return list(self._entries)

    def save(self, entries: list[HighScoreEntry]) -> None:
        self._entries = list(entries[:MAX_HIGH_SCORES])


class FileHighScoreStore:
    """JSON file backend (used on desktop Pyxel via user_data_dir)."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> list[HighScoreEntry]:
        try:
            if not self.path.is_file():
                return []
            return deserialize_entries(self.path.read_text(encoding="utf-8"))
        except OSError:
            return []

    def save(self, entries: list[HighScoreEntry]) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(serialize_entries(entries), encoding="utf-8")
        except OSError:
            pass


class BrowserHighScoreStore:
    """Browser localStorage backend for Pyodide / Pyxel Code Maker."""

    def __init__(self, storage: object, key: str = STORAGE_KEY) -> None:
        self._storage = storage
        self._key = key

    def load(self) -> list[HighScoreEntry]:
        try:
            raw = self._storage.getItem(self._key)  # type: ignore[attr-defined]
            if not isinstance(raw, str):
                return []
            return deserialize_entries(raw)
        except AttributeError, OSError, RuntimeError, TypeError:
            return []

    def save(self, entries: list[HighScoreEntry]) -> None:
        with suppress(AttributeError, OSError, RuntimeError, TypeError):
            self._storage.setItem(  # type: ignore[attr-defined]
                self._key, serialize_entries(entries)
            )


def create_default_store() -> HighScoreBackend:
    """Select browser localStorage in Pyodide, user_data_dir on desktop, or memory."""
    with suppress(ImportError, AttributeError, OSError, RuntimeError):
        import js  # type: ignore[import-not-found]

        storage = getattr(js.window, "localStorage", None)
        if storage is not None:
            return BrowserHighScoreStore(storage)

    if getattr(pyxel, "width", 0) > 0:
        try:
            data_dir = Path(pyxel.user_data_dir(APP_VENDOR, APP_NAME))
            return FileHighScoreStore(data_dir / "highscores.json")
        except AttributeError, OSError, RuntimeError:
            return MemoryHighScoreStore()
    return MemoryHighScoreStore()
