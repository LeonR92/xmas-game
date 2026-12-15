from pydantic import BaseModel, ConfigDict, Field


class SongSeed(BaseModel):
    """One entry of songs.json."""

    model_config = ConfigDict(strict=True, extra="ignore")

    artist: str = Field(min_length=1)
    title: str = Field(min_length=1)
    year: int
    tags: list[str]
    difficulty: int = Field(ge=1, le=3)
    video_id: str = ""
    start_seconds: int = Field(ge=0)
    fallback_url: str = ""


class SongStats(BaseModel):
    total: int
    by_status: dict[str, int]
