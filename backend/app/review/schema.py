from typing import Self

from pydantic import BaseModel, ConfigDict, Field, StrictInt, model_validator

from app.songs.models import ReviewStatus


class PipelineInfo(BaseModel):
    flags: list[str]
    year_status: str | None
    mb_year: int | None
    year_diff: int | None
    confidence: str | None
    embed_status: str | None
    play_status: str | None


class ReviewSongItem(BaseModel):
    id: int
    artist: str
    title: str
    year: int
    tags: list[str]
    difficulty: int
    video_id: str
    start_seconds: int
    fallback_url: str
    review_status: ReviewStatus
    pipeline: PipelineInfo | None


class ReviewSongList(BaseModel):
    total: int
    items: list[ReviewSongItem]


class ReviewPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_status: ReviewStatus | None = None
    start_seconds: StrictInt | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def require_a_change(self) -> Self:
        if self.review_status is None and self.start_seconds is None:
            raise ValueError("send review_status or start_seconds")
        return self
