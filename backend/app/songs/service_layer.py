import json
from pathlib import Path
from random import Random

from pydantic import TypeAdapter, ValidationError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.songs.exceptions import InvalidSongFile, SongNotFound
from app.songs.models import ReviewStatus, Song
from app.songs.schema import SongSeed, SongStats

CHRISTMAS_TAG = "christmas"
ELIGIBLE_STATUSES = (ReviewStatus.GOOD, ReviewStatus.UNREVIEWED)
SEED_ADAPTER = TypeAdapter(list[SongSeed])


def parse_seed_file(path: Path) -> list[SongSeed]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise InvalidSongFile(f"Cannot read {path}: {error}") from error
    if not isinstance(raw, list):
        raise InvalidSongFile("songs.json must contain a list")
    try:
        return SEED_ADAPTER.validate_python(raw)
    except ValidationError as error:
        raise InvalidSongFile(str(error)) from error


async def load_seed(session: AsyncSession, path: Path) -> int:
    """Insert songs that are not in the database yet. Keep marks and edits of known songs."""
    seeds = parse_seed_file(path)
    existing = {
        (artist, title)
        for artist, title in (await session.execute(select(Song.artist, Song.title)))
    }
    added = 0
    for seed in seeds:
        key = (seed.artist, seed.title)
        if key in existing:
            continue
        existing.add(key)
        session.add(Song(**seed.model_dump()))
        added += 1
    await session.commit()
    return added


async def get_song(session: AsyncSession, song_id: int) -> Song:
    song = await session.get(Song, song_id)
    if song is None:
        raise SongNotFound
    return song


async def set_review_status(session: AsyncSession, song_id: int, status: ReviewStatus) -> Song:
    song = await get_song(session, song_id)
    song.review_status = status
    await session.commit()
    return song


async def count_by_status(session: AsyncSession) -> dict[ReviewStatus, int]:
    rows = await session.execute(
        select(Song.review_status, func.count()).group_by(Song.review_status)
    )
    return {status: count for status, count in rows.all()}  # noqa: C416


async def build_stats(session: AsyncSession) -> SongStats:
    counts = await count_by_status(session)
    by_status = {status.value: counts.get(status, 0) for status in ReviewStatus}
    return SongStats(total=sum(by_status.values()), by_status=by_status)


async def pick_song(
    session: AsyncSession, rng: Random, exclude_ids: set[int], *, christmas: bool
) -> Song | None:
    """Pick an unused song that is good or unreviewed. Christmas songs only in the bonus."""
    query = select(Song).where(Song.review_status.in_(ELIGIBLE_STATUSES)).order_by(Song.id)
    pool = [song for song in (await session.scalars(query)) if song.id not in exclude_ids]
    if christmas:
        candidates = [song for song in pool if CHRISTMAS_TAG in song.tags] or pool
    else:
        candidates = [song for song in pool if CHRISTMAS_TAG not in song.tags]
    return rng.choice(candidates) if candidates else None
