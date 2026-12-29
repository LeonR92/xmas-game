"""Songs slice: seed load, song choice (T34 service level) and restart persistence (T51)."""

from __future__ import annotations

import json
import random
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.songs.models as song_models
from app.songs import exceptions as song_exceptions
from app.songs import service_layer as songs_service
from app.songs.models import ReviewStatus, Song
from tests.conftest import TableFactory
from tests.support import FIXTURE_SONGS, Table, create_schema, write_songs_file


@pytest.fixture
async def sessions(tmp_path: Path) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    url = f"sqlite+aiosqlite:///{tmp_path / 'songs.db'}"
    await create_schema(url)
    engine = create_async_engine(url)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


async def status_of(
    maker: async_sessionmaker[AsyncSession], title: str, status: ReviewStatus
) -> None:
    async with maker() as session:
        row = (await session.execute(select(Song).where(Song.title == title))).scalar_one()
        await songs_service.set_review_status(session, row.id, status)


async def test_seed_load_stores_every_field_with_unreviewed_status(
    sessions: async_sessionmaker[AsyncSession], songs_file: Path
) -> None:
    async with sessions() as session:
        loaded = await songs_service.load_seed(session, songs_file)
        assert loaded == len(FIXTURE_SONGS)
        row = (
            await session.execute(select(Song).where(Song.title == "Zebra Dance Anthem"))
        ).scalar_one()
        assert (row.artist, row.year, row.tags, row.difficulty) == ("Alpha Band", 1983, [], 1)
        assert (row.video_id, row.start_seconds) == ("vidZEBRA01", 42)
        assert row.fallback_url.endswith("vidZEBRA01")
        assert row.review_status == ReviewStatus.UNREVIEWED


async def test_seed_load_twice_keeps_marks_and_adds_no_duplicates(
    sessions: async_sessionmaker[AsyncSession], songs_file: Path
) -> None:
    async with sessions() as session:
        await songs_service.load_seed(session, songs_file)
    await status_of(sessions, "Zebra Dance Anthem", ReviewStatus.BROKEN)
    async with sessions() as session:
        assert await songs_service.load_seed(session, songs_file) == 0
        counts = await songs_service.count_by_status(session)
    assert counts[ReviewStatus.BROKEN] == 1
    assert sum(counts.values()) == len(FIXTURE_SONGS)


@pytest.mark.parametrize(
    "change",
    [
        {"year": "1983"},
        {"difficulty": 4},
        {"difficulty": 0},
        {"start_seconds": -1},
        {"tags": "christmas"},
        {"title": None},
    ],
)
async def test_seed_load_rejects_invalid_rows(
    sessions: async_sessionmaker[AsyncSession], tmp_path: Path, change: dict[str, Any]
) -> None:
    bad = {**FIXTURE_SONGS[0], **change}
    path = write_songs_file(tmp_path / "bad.json", [bad])
    async with sessions() as session:
        with pytest.raises(song_exceptions.InvalidSongFile):
            await songs_service.load_seed(session, path)
        assert await songs_service.count_by_status(session) == {}


async def test_seed_load_rejects_a_file_that_is_not_a_list(
    sessions: async_sessionmaker[AsyncSession], tmp_path: Path
) -> None:
    path = tmp_path / "obj.json"
    path.write_text(json.dumps({"songs": []}), encoding="utf-8")
    async with sessions() as session:
        with pytest.raises(song_exceptions.InvalidSongFile):
            await songs_service.load_seed(session, path)


async def test_pick_chooses_only_unused_good_or_unreviewed_songs(
    sessions: async_sessionmaker[AsyncSession], songs_file: Path
) -> None:
    async with sessions() as session:
        await songs_service.load_seed(session, songs_file)
    await status_of(sessions, "Ocelot Carnival", ReviewStatus.BROKEN)
    await status_of(sessions, "Narwhal Skyline", ReviewStatus.NEEDS_CHECK)
    await status_of(sessions, "Walrus Moonlight", ReviewStatus.GOOD)
    rng = random.Random(7)
    used: set[int] = set()
    picked: list[str] = []
    async with sessions() as session:
        while True:
            song = await songs_service.pick_song(session, rng, used, now=0.0, christmas=False)
            if song is None:
                break
            used.add(song.id)
            picked.append(song.title)
    assert sorted(picked) == sorted(
        ["Zebra Dance Anthem", "Quokka Night Fever", "Walrus Moonlight", "Pangolin Heartbeat"]
    )


async def test_pick_christmas_prefers_christmas_songs(
    sessions: async_sessionmaker[AsyncSession], songs_file: Path
) -> None:
    async with sessions() as session:
        await songs_service.load_seed(session, songs_file)
        for seed in range(10):
            song = await songs_service.pick_song(
                session, random.Random(seed), set(), now=0.0, christmas=True
            )
            assert song is not None
            assert "christmas" in song.tags


async def test_set_review_status_for_unknown_song_fails(
    sessions: async_sessionmaker[AsyncSession],
) -> None:
    async with sessions() as session:
        with pytest.raises(song_exceptions.SongNotFound):
            await songs_service.set_review_status(session, 999, ReviewStatus.GOOD)


def test_review_status_values() -> None:
    assert {s.value for s in song_models.ReviewStatus} == {
        "unreviewed",
        "good",
        "broken",
        "needs_check",
    }


def test_songs_and_marks_survive_a_restart(make_table: TableFactory, songs_file: Path) -> None:
    first: Table = make_table(db_name="restart.db")
    first.set_status("Zebra Dance Anthem", "broken")
    first.set_status("Walrus Moonlight", "good")
    first.start()
    code = first.code
    stats = first.client.get("/api/songs/stats").json()
    assert stats["total"] == len(FIXTURE_SONGS)
    first.close()

    second = make_table(db_name="restart.db")  # same database, new process state
    stats = second.client.get("/api/songs/stats").json()
    assert stats["total"] == len(FIXTURE_SONGS)  # no duplicates after a second seed load
    assert stats["by_status"]["broken"] == 1
    assert stats["by_status"]["good"] == 1
    assert stats["by_status"]["unreviewed"] == len(FIXTURE_SONGS) - 2
    # a game in progress is lost (G32)
    response = second.client.post(f"/api/rooms/{code}/join", json={"name": "Ben"})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "room_not_found"
    second.client.post("/api/rooms", json={"name": "Anna"})  # and a new room works
