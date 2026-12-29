import json
from dataclasses import dataclass, field
from pathlib import Path
from random import Random
from statistics import fmean

from pydantic import TypeAdapter, ValidationError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.songs.exceptions import InvalidSongFile, SongNotFound
from app.songs.models import ReviewStatus, Song
from app.songs.pipeline_state import PipelineEntry, load_pipeline_state, song_key
from app.songs.schema import Era, SongSeed, SongStats

CHRISTMAS_TAG = "christmas"
ELIGIBLE_STATUSES = (ReviewStatus.GOOD, ReviewStatus.UNREVIEWED)
SEED_ADAPTER = TypeAdapter(list[SongSeed])
ERA_YEARS = {
    Era.EIGHTIES: range(1980, 1990),
    Era.NINETIES: range(1990, 2000),
    Era.NOUGHTIES: range(2000, 2010),
    Era.MODERN: range(2010, 2100),
}
CLASSIC_YEARS = range(1980)  # before the first decade: only Mix, only Christmas draws
NEVER_PLAYED_WEIGHT = 1.0
JUST_PLAYED_WEIGHT = 0.1
RECOVERY_SECONDS = 30 * 24 * 60 * 60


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


@dataclass
class SyncReport:
    inserted: int = 0
    updated: int = 0
    flagged: int = 0
    warnings: list[str] = field(default_factory=list)


def apply_file_fields(song: Song, seed: SongSeed) -> bool:
    """Update the pipeline fields of a known song. Return True when anything changed.

    start_seconds and review_status are never taken from the file, except that a
    changed video_id puts the status back to unreviewed.
    """
    changed = False
    for name in ("year", "tags", "difficulty", "fallback_url"):
        value = getattr(seed, name)
        if getattr(song, name) != value:
            setattr(song, name, value)
            changed = True
    if song.video_id != seed.video_id:
        song.video_id = seed.video_id
        song.review_status = ReviewStatus.UNREVIEWED
        changed = True
    return changed


async def sync_songs(
    session: AsyncSession, songs_path: Path, state_path: Path | None = None
) -> SyncReport:
    """Sync songs.json and the pipeline state into the database (D20). Idempotent.

    Songs that are no longer in the file stay in the database.
    """
    seeds = parse_seed_file(songs_path)
    report = SyncReport()
    entries: dict[str, PipelineEntry] = {}
    if state_path is not None:
        entries, report.warnings = load_pipeline_state(state_path)
    known = {(song.artist, song.title): song for song in await session.scalars(select(Song))}
    for seed in seeds:
        key = (seed.artist, seed.title)
        song = known.get(key)
        if song is None:
            known[key] = Song(**seed.model_dump(), review_status=ReviewStatus.UNREVIEWED)
            session.add(known[key])
            report.inserted += 1
        elif apply_file_fields(song, seed):
            report.updated += 1
    for (artist, title), song in known.items():
        entry = entries.get(song_key(artist, title))
        if entry and entry.needs_check and song.review_status is ReviewStatus.UNREVIEWED:
            song.review_status = ReviewStatus.NEEDS_CHECK
            report.flagged += 1
    await session.commit()
    return report


async def load_seed(session: AsyncSession, path: Path) -> int:
    """Insert songs that are not in the database yet. Return how many were added."""
    return (await sync_songs(session, path)).inserted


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


def play_weight(last_played_at: float | None, now: float) -> float:
    """The chance of a song: low right after it was played, back to normal after 30 days."""
    if last_played_at is None:
        return NEVER_PLAYED_WEIGHT
    recovered = min(max((now - last_played_at) / RECOVERY_SECONDS, 0.0), 1.0)
    return JUST_PLAYED_WEIGHT + (NEVER_PLAYED_WEIGHT - JUST_PLAYED_WEIGHT) * recovered


async def pick_song(
    session: AsyncSession,
    rng: Random,
    exclude_ids: set[int],
    *,
    now: float,
    christmas: bool,
    era: Era = Era.MIX,
) -> Song | None:
    """Pick an unused song that is good or unreviewed. Christmas songs only in the bonus.

    Recently played songs are less likely. Mix picks a decade first, so a large decade does
    not crowd out the others. The decade chance follows the average weight of its songs.
    """
    query = select(Song).where(Song.review_status.in_(ELIGIBLE_STATUSES)).order_by(Song.id)
    pool = [song for song in (await session.scalars(query)) if song.id not in exclude_ids]
    if era is not Era.MIX:
        pool = [song for song in pool if song.year in ERA_YEARS[era]]
    if christmas:
        candidates = [song for song in pool if CHRISTMAS_TAG in song.tags] or pool
    else:
        candidates = [
            song
            for song in pool
            if CHRISTMAS_TAG not in song.tags and song.year not in CLASSIC_YEARS
        ]
    weights = {song.id: play_weight(song.last_played_at, now) for song in candidates}
    if era is Era.MIX:
        year_groups = (CLASSIC_YEARS, *ERA_YEARS.values())
        groups = [[s for s in candidates if s.year in years] for years in year_groups]
        groups = [group for group in groups if group]
        if len(groups) > 1:
            averages = [fmean(weights[s.id] for s in group) for group in groups]
            candidates = rng.choices(groups, weights=averages)[0]
    if not candidates:
        return None
    return rng.choices(candidates, weights=[weights[s.id] for s in candidates])[0]
