"""R4: validate the shipped data/mix/songs.json, the list that the game plays."""

import json
from pathlib import Path
from typing import Any

import pytest

from xmas_pipeline.decisions import normalize_name, song_key

MIX = Path(__file__).resolve().parents[2] / "data" / "mix"
Songs = list[dict[str, Any]]


@pytest.fixture(scope="module")
def songs() -> Songs:
    loaded: Songs = json.loads((MIX / "songs.json").read_text(encoding="utf-8"))
    return loaded


def test_mix_has_enough_normal_and_christmas_songs(songs: Songs) -> None:
    christmas = sum("christmas" in song["tags"] for song in songs)
    assert christmas >= 60
    assert len(songs) - christmas >= 570


def test_mix_has_no_song_and_no_video_twice(songs: Songs) -> None:
    names = [(normalize_name(s["artist"]), normalize_name(s["title"])) for s in songs]
    videos = [s["video_id"] for s in songs]
    assert sorted(n for n in set(names) if names.count(n) > 1) == []
    assert sorted(v for v in set(videos) if videos.count(v) > 1) == []


def test_every_mix_song_can_be_played(songs: Songs) -> None:
    problems = [
        song["title"]
        for song in songs
        if not song["video_id"]
        or not song["fallback_url"].startswith("https://")
        or song["difficulty"] not in (1, 2, 3)
        or song["start_seconds"] < 0
        or not 1900 <= song["year"] <= 2030
    ]
    assert problems == []


def test_songs_from_before_1980_are_christmas_songs(songs: Songs) -> None:
    """The game plays them only on Christmas squares in Mix."""
    assert [s["title"] for s in songs if s["year"] < 1980 and "christmas" not in s["tags"]] == []


def test_every_mix_song_has_a_pipeline_entry(songs: Songs) -> None:
    state = json.loads((MIX / "pipeline-state.json").read_text(encoding="utf-8"))
    assert [k for s in songs if (k := song_key(s["artist"], s["title"])) not in state] == []
