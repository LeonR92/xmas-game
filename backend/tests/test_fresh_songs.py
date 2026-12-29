"""Fresh songs: played songs are remembered across rooms and drawn less often (R1-R3, A1)."""

from __future__ import annotations

import random
from collections import Counter
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.songs import service_layer as songs_service
from app.songs.models import ReviewStatus, Song
from app.songs.schema import Era
from tests.conftest import TableFactory
from tests.support import (
    CHRISTMAS_TITLES,
    FIXTURE_SONGS,
    FakeClock,
    Table,
    create_schema,
    write_songs_file,
)

DAY = 24 * 60 * 60
NOW = 1_700_000_000.0
NORMAL_SQUARE = 1
CHRISTMAS_SQUARE = 7


def song(title: str, year: int, *, christmas: bool = False, played_at: float | None = None) -> Song:
    return Song(
        artist="A",
        title=title,
        year=year,
        tags=["christmas"] if christmas else [],
        difficulty=1,
        video_id="v",
        start_seconds=0,
        fallback_url="",
        review_status=ReviewStatus.UNREVIEWED,
        last_played_at=played_at,
    )


@pytest.fixture
async def session(tmp_path: Path) -> AsyncIterator[AsyncSession]:
    url = f"sqlite+aiosqlite:///{tmp_path / 'fresh.db'}"
    await create_schema(url)
    engine = create_async_engine(url)
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        yield session
    await engine.dispose()


async def draw_titles(
    session: AsyncSession,
    draws: int,
    *,
    christmas: bool = False,
    era: Era = Era.MIX,
    now: float = NOW,
) -> Counter[str]:
    """Draw many times with a seeded random. An empty draw counts as ''."""
    rng = random.Random(11)
    titles: Counter[str] = Counter()
    for _ in range(draws):
        found = await songs_service.pick_song(
            session, rng, set(), now=now, christmas=christmas, era=era
        )
        titles[found.title if found else ""] += 1
    return titles


def played_times(table: Table) -> dict[str, float | None]:
    async def run() -> dict[str, float | None]:
        async with table.app.state.sessionmaker() as session:
            rows = await session.scalars(select(Song))
            return {row.title: row.last_played_at for row in rows}

    portal = table.client.portal
    assert portal is not None
    return portal.call(run)


@pytest.mark.parametrize(
    ("age", "weight"),
    [
        (None, 1.0),
        (0, 0.1),
        (15 * DAY, 0.55),
        (30 * DAY, 1.0),
        (31 * DAY, 1.0),
        (-DAY, 0.1),
    ],
)
def test_weight_rises_from_a_tenth_to_one_over_thirty_days(
    age: float | None, weight: float
) -> None:
    played_at = None if age is None else NOW - age
    assert songs_service.play_weight(played_at, NOW) == pytest.approx(weight)


def test_a_drawn_song_gets_the_time_of_the_app_clock(make_table: TableFactory) -> None:
    clock = FakeClock()
    table = make_table(clock=clock).start()
    first = table.game.turn.song.title
    times = played_times(table)
    assert times.pop(first) == clock.now
    assert set(times.values()) == {None}


def test_the_replacement_from_next_song_is_saved_too(make_table: TableFactory) -> None:
    clock = FakeClock()
    table = make_table(clock=clock).start()
    first_played_at = clock.now
    first = table.game.turn.song.title
    clock.advance(60)
    assert table.send(table.dj, "next_song")["type"] == "state"
    replacement = table.game.turn.song.title
    assert replacement != first
    times = played_times(table)
    assert times[replacement] == clock.now
    assert times[first] == first_played_at


def test_played_times_survive_a_restart_and_a_sync_and_still_apply(
    make_table: TableFactory, tmp_path: Path
) -> None:
    clock = FakeClock()
    first = make_table(db_name="memory.db", clock=clock).start()
    played = first.game.turn.song.title
    first.close()

    # The new file changes every known song and tries to reset the memory.
    changed = [{**s, "difficulty": 3, "last_played_at": None} for s in FIXTURE_SONGS]
    path = write_songs_file(tmp_path / "changed.json", changed)
    second = make_table(db_name="memory.db", clock=clock, seed_path=path)
    assert played_times(second)[played] == clock.now

    async def draws() -> Counter[str]:
        async with second.app.state.sessionmaker() as session:
            return await draw_titles(session, 2000, now=clock.now)

    portal = second.client.portal
    assert portal is not None
    counts = portal.call(draws)
    unplayed = [count for title, count in counts.items() if title != played]
    assert 0 < counts[played] < min(unplayed) / 3


async def test_a_just_played_song_is_rarer_but_still_possible(session: AsyncSession) -> None:
    session.add_all([song("played", 1985, played_at=NOW), song("fresh", 1985)])
    await session.commit()
    counts = await draw_titles(session, 1100)
    assert 60 < counts["played"] < 140  # expected 1 in 11


async def test_decades_without_played_songs_have_equal_chances(session: AsyncSession) -> None:
    session.add_all([song(f"eighties{i}", 1985) for i in range(20)])
    session.add_all([song("nineties", 1995), song("noughties", 2005), song("modern", 2015)])
    await session.commit()
    counts = await draw_titles(session, 4000)
    eighties = sum(count for title, count in counts.items() if title.startswith("eighties"))
    for count in (eighties, counts["nineties"], counts["noughties"], counts["modern"]):
        assert 900 < count < 1100


async def test_a_fully_played_decade_is_rarer(session: AsyncSession) -> None:
    session.add_all([song(f"old{i}", 1985, played_at=NOW) for i in range(20)])
    session.add(song("nineties", 1995))
    await session.commit()
    counts = await draw_titles(session, 2200)
    assert 140 < 2200 - counts["nineties"] < 260  # expected 0.1 / 1.1 = 200


async def test_a_decade_chance_follows_its_average_weight(session: AsyncSession) -> None:
    session.add_all([song("played", 1985, played_at=NOW), song("unplayed", 1985)])
    session.add(song("nineties", 1995))
    await session.commit()
    counts = await draw_titles(session, 3100)
    assert 1000 < counts["played"] + counts["unplayed"] < 1200  # expected 0.55 / 1.55 = 1100


async def test_classics_are_one_extra_group_in_mix_on_christmas_draws(
    session: AsyncSession,
) -> None:
    session.add_all([song(f"classic{i}", 1950 + i, christmas=True) for i in range(10)])
    session.add(song("eighties", 1985, christmas=True))
    await session.commit()
    counts = await draw_titles(session, 1000, christmas=True)
    assert 440 < counts["eighties"] < 560
    assert sum(counts.values()) == 1000
    assert all(counts[f"classic{i}"] > 0 for i in range(10))


@pytest.mark.parametrize("era", [era for era in Era if era is not Era.MIX])
async def test_a_single_decade_never_plays_classics(session: AsyncSession, era: Era) -> None:
    session.add_all([song("tagged", 1979, christmas=True), song("untagged", 1970)])
    await session.commit()
    assert await draw_titles(session, 20, christmas=True, era=era) == {"": 20}
    assert await draw_titles(session, 20, era=era) == {"": 20}


async def test_normal_squares_never_play_classics_even_untagged(session: AsyncSession) -> None:
    session.add_all([song("tagged", 1979, christmas=True), song("untagged", 1979)])
    await session.commit()
    assert await draw_titles(session, 20) == {"": 20}
    session.add(song("boundary", 1980))
    await session.commit()
    assert await draw_titles(session, 20) == {"boundary": 20}


CLASSIC_CHRISTMAS = {**FIXTURE_SONGS[6], "artist": "Old", "title": "Sleigh Oldie", "year": 1958}
CLASSIC_PLAIN = {**FIXTURE_SONGS[0], "artist": "Old", "title": "Plain Oldie", "year": 1965}


def drawn_on(table: Table, square: int, draws: int) -> set[str]:
    titles = set()
    for _ in range(draws):
        table.turn_at(square)
        titles.add(table.game.turn.song.title)
    return titles


def open_table(make_table: TableFactory, tmp_path: Path, era: str) -> Table:
    songs: list[dict[str, Any]] = [*FIXTURE_SONGS, CLASSIC_CHRISTMAS, CLASSIC_PLAIN]
    table = make_table(seed_path=write_songs_file(tmp_path / "classics.json", songs))
    response = table.client.post("/api/rooms", json={"name": "Anna", "era": era})
    assert response.status_code == 201, response.text
    table.code = response.json()["code"]
    table.tokens[0] = response.json()["token"]
    table.connect(0)
    table.join_room()
    table.connect(1)
    return table


def test_a_mix_game_plays_classics_only_on_christmas_squares(
    make_table: TableFactory, tmp_path: Path
) -> None:
    table = open_table(make_table, tmp_path, "mix")
    # Three draws use up the three Christmas songs. Later draws fall back to the whole pool.
    assert drawn_on(table, CHRISTMAS_SQUARE, 3) == {*CHRISTMAS_TITLES, "Sleigh Oldie"}
    assert not drawn_on(table, NORMAL_SQUARE, 30) & {"Sleigh Oldie", "Plain Oldie"}


def test_an_eighties_game_never_plays_classics(make_table: TableFactory, tmp_path: Path) -> None:
    table = open_table(make_table, tmp_path, "80s")
    titles = drawn_on(table, CHRISTMAS_SQUARE, 30) | drawn_on(table, NORMAL_SQUARE, 30)
    assert not titles & {"Sleigh Oldie", "Plain Oldie"}
