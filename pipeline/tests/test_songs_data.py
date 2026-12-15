"""T46: validate the shipped data/songs.json."""

import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import pytest

SONGS_PATH = Path(__file__).resolve().parents[2] / "data" / "songs.json"
ALLOWED_TAGS = {"christmas", "one-hit-wonder", "early", "mid", "late"}


@pytest.fixture(scope="module")
def songs() -> list[dict[str, Any]]:
    loaded: list[dict[str, Any]] = json.loads(SONGS_PATH.read_text(encoding="utf-8"))
    return loaded


def test_t46_has_at_least_150_songs(songs: list[dict[str, Any]]) -> None:
    assert len(songs) >= 150


def test_t46_has_at_least_six_christmas_songs(songs: list[dict[str, Any]]) -> None:
    assert sum(1 for s in songs if "christmas" in s["tags"]) >= 6


def test_t46_every_song_has_valid_fields(songs: list[dict[str, Any]]) -> None:
    problems: list[str] = []
    for index, song in enumerate(songs):
        label = f"#{index} {song.get('artist')} - {song.get('title')}"
        for field in ("artist", "title"):
            if not isinstance(song.get(field), str) or not song[field].strip():
                problems.append(f"{label}: bad {field}")
        year = song.get("year")
        if not isinstance(year, int) or isinstance(year, bool) or not 1980 <= year <= 1989:
            problems.append(f"{label}: year {year!r}")
        tags = song.get("tags")
        if not isinstance(tags, list) or not set(tags) <= ALLOWED_TAGS:
            problems.append(f"{label}: tags {tags!r}")
        difficulty = song.get("difficulty")
        if (
            not isinstance(difficulty, int)
            or isinstance(difficulty, bool)
            or not 1 <= difficulty <= 3
        ):
            problems.append(f"{label}: difficulty {difficulty!r}")
        if not isinstance(song.get("video_id"), str):
            problems.append(f"{label}: video_id not a string")
        start = song.get("start_seconds")
        if not isinstance(start, int) or isinstance(start, bool) or start < 0:
            problems.append(f"{label}: start_seconds {start!r}")
        url = song.get("fallback_url")
        parsed = urlparse(url) if isinstance(url, str) else None
        if parsed is None or parsed.scheme not in {"http", "https"} or not parsed.netloc:
            problems.append(f"{label}: fallback_url {url!r}")
    assert problems == []
