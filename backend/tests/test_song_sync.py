"""D20 song sync: songs.json plus the optional pipeline-state.json."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.songs import service_layer as songs_service
from app.songs.models import ReviewStatus, Song
from tests.conftest import TableFactory
from tests.support import FIXTURE_SONGS, create_schema, write_songs_file

ZEBRA = "Alpha Band|Zebra Dance Anthem"
QUOKKA = "Bravo Crew|Quokka Night Fever"


@pytest.fixture
async def sessions(tmp_path: Path) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    url = f"sqlite+aiosqlite:///{tmp_path / 'sync.db'}"
    await create_schema(url)
    engine = create_async_engine(url)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


def song_with(title: str, **changes: Any) -> list[dict[str, Any]]:
    return [{**s, **changes} if s["title"] == title else s for s in FIXTURE_SONGS]


def write_state(path: Path, state: Any) -> Path:
    path.write_text(json.dumps(state), encoding="utf-8")
    return path


async def fetch(maker: async_sessionmaker[AsyncSession], title: str) -> Song:
    async with maker() as session:
        return (await session.execute(select(Song).where(Song.title == title))).scalar_one()


async def mark(maker: async_sessionmaker[AsyncSession], title: str, **fields: Any) -> None:
    async with maker() as session:
        song = (await session.execute(select(Song).where(Song.title == title))).scalar_one()
        for name, value in fields.items():
            setattr(song, name, value)
        await session.commit()


async def sync(
    maker: async_sessionmaker[AsyncSession], songs: Path, state: Path | None = None
) -> songs_service.SyncReport:
    async with maker() as session:
        return await songs_service.sync_songs(session, songs, state)


async def test_new_songs_are_inserted_as_unreviewed(
    sessions: async_sessionmaker[AsyncSession], songs_file: Path
) -> None:
    report = await sync(sessions, songs_file)
    assert report.inserted == len(FIXTURE_SONGS)
    assert report.warnings == []
    assert (await fetch(sessions, "Zebra Dance Anthem")).review_status == ReviewStatus.UNREVIEWED


async def test_pipeline_fields_update_but_start_seconds_and_status_stay(
    sessions: async_sessionmaker[AsyncSession], songs_file: Path, tmp_path: Path
) -> None:
    await sync(sessions, songs_file)
    await mark(sessions, "Zebra Dance Anthem", review_status=ReviewStatus.GOOD, start_seconds=77)
    changed = write_songs_file(
        tmp_path / "changed.json",
        song_with(
            "Zebra Dance Anthem",
            year=1982,
            tags=["early"],
            difficulty=3,
            fallback_url="https://music.example/new",
            start_seconds=5,
        ),
    )
    report = await sync(sessions, changed)
    song = await fetch(sessions, "Zebra Dance Anthem")
    assert (song.year, song.tags, song.difficulty) == (1982, ["early"], 3)
    assert song.fallback_url == "https://music.example/new"
    assert song.start_seconds == 77  # set on the review page, never overwritten
    assert song.review_status == ReviewStatus.GOOD
    assert song.video_id == "vidZEBRA01"
    assert report.updated == 1
    assert report.inserted == 0


async def test_changed_video_id_resets_status_but_keeps_start_seconds(
    sessions: async_sessionmaker[AsyncSession], songs_file: Path, tmp_path: Path
) -> None:
    await sync(sessions, songs_file)
    await mark(sessions, "Zebra Dance Anthem", review_status=ReviewStatus.BROKEN, start_seconds=77)
    changed = write_songs_file(
        tmp_path / "changed.json", song_with("Zebra Dance Anthem", video_id="vidNEWNEW01")
    )
    await sync(sessions, changed)
    song = await fetch(sessions, "Zebra Dance Anthem")
    assert song.video_id == "vidNEWNEW01"
    assert song.review_status == ReviewStatus.UNREVIEWED
    assert song.start_seconds == 77


async def test_pipeline_flag_makes_only_unreviewed_songs_needs_check(
    sessions: async_sessionmaker[AsyncSession], songs_file: Path, tmp_path: Path
) -> None:
    await sync(sessions, songs_file)
    await mark(sessions, "Quokka Night Fever", review_status=ReviewStatus.GOOD)
    await mark(sessions, "Walrus Moonlight", review_status=ReviewStatus.BROKEN)
    state = write_state(
        tmp_path / "state.json",
        {
            ZEBRA: {"needs_check": True, "flags": ["low_confidence"]},
            QUOKKA: {"needs_check": True, "flags": ["year_mismatch"]},
            "Charlie Group|Walrus Moonlight": {"needs_check": True, "flags": []},
            "Delta Duo|Pangolin Heartbeat": {"needs_check": False, "flags": []},
        },
    )
    report = await sync(sessions, songs_file, state)
    assert (await fetch(sessions, "Zebra Dance Anthem")).review_status == ReviewStatus.NEEDS_CHECK
    assert (await fetch(sessions, "Quokka Night Fever")).review_status == ReviewStatus.GOOD
    assert (await fetch(sessions, "Walrus Moonlight")).review_status == ReviewStatus.BROKEN
    assert (await fetch(sessions, "Pangolin Heartbeat")).review_status == ReviewStatus.UNREVIEWED
    assert report.flagged == 1


async def test_flag_applies_to_a_song_inserted_in_the_same_run(
    sessions: async_sessionmaker[AsyncSession], songs_file: Path, tmp_path: Path
) -> None:
    state = write_state(tmp_path / "state.json", {ZEBRA: {"needs_check": True}})
    await sync(sessions, songs_file, state)
    assert (await fetch(sessions, "Zebra Dance Anthem")).review_status == ReviewStatus.NEEDS_CHECK


async def test_sync_is_idempotent(
    sessions: async_sessionmaker[AsyncSession], songs_file: Path, tmp_path: Path
) -> None:
    state = write_state(tmp_path / "state.json", {ZEBRA: {"needs_check": True}})
    await sync(sessions, songs_file, state)
    second = await sync(sessions, songs_file, state)
    assert (second.inserted, second.updated, second.flagged) == (0, 0, 0)
    async with sessions() as session:
        counts = await songs_service.count_by_status(session)
    assert sum(counts.values()) == len(FIXTURE_SONGS)
    assert counts[ReviewStatus.NEEDS_CHECK] == 1


async def test_songs_removed_from_the_file_stay_in_the_database(
    sessions: async_sessionmaker[AsyncSession], songs_file: Path, tmp_path: Path
) -> None:
    await sync(sessions, songs_file)
    smaller = write_songs_file(tmp_path / "smaller.json", FIXTURE_SONGS[:2])
    await sync(sessions, smaller)
    assert (await fetch(sessions, "Santa Lemur Bells")).title == "Santa Lemur Bells"
    async with sessions() as session:
        assert sum((await songs_service.count_by_status(session)).values()) == len(FIXTURE_SONGS)


@pytest.mark.parametrize("kind", ["missing", "not_json", "not_an_object"])
async def test_missing_or_invalid_pipeline_state_is_a_warning(
    sessions: async_sessionmaker[AsyncSession], songs_file: Path, tmp_path: Path, kind: str
) -> None:
    state = tmp_path / "state.json"
    if kind == "not_json":
        state.write_text("{oops", encoding="utf-8")
    elif kind == "not_an_object":
        state.write_text("[1, 2]", encoding="utf-8")
    report = await sync(sessions, songs_file, state)
    assert report.inserted == len(FIXTURE_SONGS)
    assert len(report.warnings) == 1
    assert "pipeline" in report.warnings[0].lower()


async def test_malformed_state_entries_are_ignored(
    sessions: async_sessionmaker[AsyncSession], songs_file: Path, tmp_path: Path
) -> None:
    state = write_state(
        tmp_path / "state.json", {ZEBRA: "broken entry", QUOKKA: {"needs_check": "yes"}}
    )
    report = await sync(sessions, songs_file, state)
    assert report.flagged == 0


def test_startup_syncs_songs_and_pipeline_flags(make_table: TableFactory, tmp_path: Path) -> None:
    state = write_state(tmp_path / "state.json", {ZEBRA: {"needs_check": True}})
    table = make_table(state_path=state)
    stats = table.client.get("/api/songs/stats").json()
    assert stats["total"] == len(FIXTURE_SONGS)
    assert stats["by_status"]["needs_check"] == 1


def test_startup_survives_a_missing_pipeline_state(
    make_table: TableFactory, tmp_path: Path
) -> None:
    table = make_table(state_path=tmp_path / "nope.json")
    assert table.client.get("/api/songs/stats").json()["total"] == len(FIXTURE_SONGS)
