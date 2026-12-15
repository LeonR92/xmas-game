"""Review: admin passphrase check, rate limit, list and edit songs. No HTTP types."""

import secrets
from collections.abc import Callable
from typing import Any

from sqlalchemy import ColumnElement, Select, case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.review.exceptions import (
    InvalidStatusFilter,
    ReviewDisabled,
    TooManyAttempts,
    WrongPassphrase,
)
from app.review.schema import PipelineInfo, ReviewSongItem, ReviewSongList
from app.songs import service_layer as songs_service
from app.songs.models import ReviewStatus, Song
from app.songs.pipeline_state import PipelineEntry, PipelineStateReader, song_key

STATUS_ORDER = {
    ReviewStatus.NEEDS_CHECK: 0,
    ReviewStatus.UNREVIEWED: 1,
    ReviewStatus.BROKEN: 2,
    ReviewStatus.GOOD: 3,
}


class RateLimiter:
    """Wrong tries for each IP address in a sliding window. Kept in memory."""

    def __init__(
        self, clock: Callable[[], float], max_failures: int, window_seconds: float
    ) -> None:
        self.clock = clock
        self.max_failures = max_failures
        self.window_seconds = window_seconds
        self.failures: dict[str, list[float]] = {}

    def recent_failures(self, ip: str) -> list[float]:
        cutoff = self.clock() - self.window_seconds
        recent = [t for t in self.failures.get(ip, []) if t > cutoff]
        if recent:
            self.failures[ip] = recent
        else:
            self.failures.pop(ip, None)
        return recent

    def is_blocked(self, ip: str) -> bool:
        return len(self.recent_failures(ip)) >= self.max_failures

    def record_failure(self, ip: str) -> None:
        self.recent_failures(ip)
        self.failures.setdefault(ip, []).append(self.clock())


class ReviewService:
    def __init__(
        self, passphrase: str | None, limiter: RateLimiter, pipeline: PipelineStateReader
    ) -> None:
        self.passphrase = passphrase
        self.limiter = limiter
        self.pipeline = pipeline

    def authorize(self, ip: str, supplied: str | None) -> None:
        if not self.passphrase:
            raise ReviewDisabled
        if self.limiter.is_blocked(ip):
            raise TooManyAttempts
        expected = self.passphrase.encode()
        if supplied is None or not secrets.compare_digest(supplied.encode(), expected):
            self.limiter.record_failure(ip)
            raise WrongPassphrase


def parse_status_filter(raw: str) -> ReviewStatus | None:
    if raw == "":
        return None
    try:
        return ReviewStatus(raw)
    except ValueError as error:
        raise InvalidStatusFilter from error


def to_item(song: Song, entries: dict[str, PipelineEntry]) -> ReviewSongItem:
    entry = entries.get(song_key(song.artist, song.title))
    pipeline = (
        PipelineInfo(
            flags=entry.flags,
            year_status=entry.year_status,
            mb_year=entry.mb_year,
            year_diff=entry.year_diff,
            confidence=entry.confidence,
            embed_status=entry.embed_status,
            play_status=entry.play_status,
        )
        if entry
        else None
    )
    return ReviewSongItem(
        id=song.id,
        artist=song.artist,
        title=song.title,
        year=song.year,
        tags=song.tags,
        difficulty=song.difficulty,
        video_id=song.video_id,
        start_seconds=song.start_seconds,
        fallback_url=song.fallback_url,
        review_status=song.review_status,
        pipeline=pipeline,
    )


def filters(status: ReviewStatus | None, q: str) -> list[ColumnElement[bool]]:
    conditions: list[ColumnElement[bool]] = []
    if status is not None:
        conditions.append(Song.review_status == status)
    if q:
        conditions.append(
            or_(Song.artist.icontains(q, autoescape=True), Song.title.icontains(q, autoescape=True))
        )
    return conditions


def ordered_page(conditions: list[ColumnElement[bool]], offset: int, limit: int) -> Select[Song]:
    rank: Any = case(STATUS_ORDER, value=Song.review_status, else_=len(STATUS_ORDER))
    return (
        select(Song)
        .where(*conditions)
        .order_by(rank, Song.year, Song.artist, Song.title, Song.id)
        .offset(offset)
        .limit(limit)
    )


async def list_songs(
    session: AsyncSession,
    pipeline: PipelineStateReader,
    *,
    status: str,
    q: str,
    offset: int,
    limit: int,
) -> ReviewSongList:
    conditions = filters(parse_status_filter(status), q.strip())
    total = await session.scalar(select(func.count()).select_from(Song).where(*conditions))
    songs = (await session.scalars(ordered_page(conditions, offset, limit))).all()
    entries = pipeline.read()
    return ReviewSongList(total=total or 0, items=[to_item(song, entries) for song in songs])


async def update_song(
    session: AsyncSession,
    pipeline: PipelineStateReader,
    song_id: int,
    review_status: ReviewStatus | None,
    start_seconds: int | None,
) -> ReviewSongItem:
    song = await songs_service.get_song(session, song_id)
    if review_status is not None:
        song.review_status = review_status
    if start_seconds is not None:
        song.start_seconds = start_seconds
    await session.commit()
    return to_item(song, pipeline.read())
