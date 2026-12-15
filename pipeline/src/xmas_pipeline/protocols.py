"""Interfaces for the outside services. Tests inject fakes of these."""

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol

from xmas_pipeline.models import PlayResult, RecordingInfo, SearchCandidate, VideoInfo


class YearSource(Protocol):
    def lookup(self, artist: str, title: str) -> RecordingInfo | None:
        """Return the first release data, None for no result, or raise ServiceError."""
        ...


class SongSearcher(Protocol):
    def search(self, artist: str, title: str) -> list[SearchCandidate]:
        """Return candidates, or raise ServiceUnavailableError."""
        ...


class VideoInfoSource(Protocol):
    def fetch(self, video_ids: list[str]) -> dict[str, VideoInfo]:
        """Return info for up to 50 IDs (absent if missing) or raise ServiceUnavailableError."""
        ...


class PlayChecker(Protocol):
    def check(self, video_id: str) -> PlayResult: ...


@dataclass
class Services:
    year_source: YearSource | None = None
    searcher: SongSearcher | None = None
    video_info: VideoInfoSource | None = None
    play_checker: PlayChecker | None = None
    sleep: Callable[[float], None] = field(default=time.sleep)
