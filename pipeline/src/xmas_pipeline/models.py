"""Plain data types and errors shared by the pipeline."""

from dataclasses import dataclass
from typing import Literal


class ServiceError(Exception):
    """One lookup failed. The step retries it and then lists the song."""


class ServiceUnavailableError(Exception):
    """A service is out (quota, network). The step stops and keeps partial results."""


@dataclass(frozen=True)
class RecordingInfo:
    first_year: int | None
    length_seconds: int | None


@dataclass(frozen=True)
class SearchCandidate:
    video_id: str
    title: str
    artists: tuple[str, ...]
    duration_seconds: int | None
    is_topic: bool


@dataclass(frozen=True)
class VideoInfo:
    embeddable: bool
    blocked_regions: frozenset[str] | None = None
    allowed_regions: frozenset[str] | None = None
    duration_seconds: int | None = None


@dataclass(frozen=True)
class PlayResult:
    status: Literal["playing", "error", "timeout"]
    error_code: int | None = None


@dataclass(frozen=True)
class RunResult:
    exit_code: int
    warnings: list[str]
    flagged_count: int
