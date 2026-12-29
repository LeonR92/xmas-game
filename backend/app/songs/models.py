from enum import StrEnum

from sqlalchemy import JSON, CheckConstraint, Enum, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class ReviewStatus(StrEnum):
    UNREVIEWED = "unreviewed"
    GOOD = "good"
    BROKEN = "broken"
    NEEDS_CHECK = "needs_check"


class Song(Base):
    __tablename__ = "songs"
    __table_args__ = (
        UniqueConstraint("artist", "title", name="uq_songs_artist_title"),
        CheckConstraint("difficulty BETWEEN 1 AND 3", name="ck_songs_difficulty"),
        CheckConstraint("start_seconds >= 0", name="ck_songs_start_seconds"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    artist: Mapped[str] = mapped_column(String(200))
    title: Mapped[str] = mapped_column(String(200))
    year: Mapped[int]
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    difficulty: Mapped[int]
    video_id: Mapped[str] = mapped_column(String(32), default="")
    start_seconds: Mapped[int] = mapped_column(default=0)
    fallback_url: Mapped[str] = mapped_column(String(500), default="")
    review_status: Mapped[ReviewStatus] = mapped_column(
        Enum(
            ReviewStatus,
            native_enum=False,
            length=16,
            values_callable=lambda members: [member.value for member in members],
        ),
        default=ReviewStatus.UNREVIEWED,
    )
    last_played_at: Mapped[float | None]  # epoch seconds of the app clock, None = never
