"""Protocol fakes and helpers for the pipeline tests. No real network."""

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from xmas_pipeline.config import PipelineConfig
from xmas_pipeline.models import (
    PlayResult,
    RecordingInfo,
    SearchCandidate,
    ServiceError,
    ServiceUnavailableError,
    VideoInfo,
)
from xmas_pipeline.protocols import (
    PlayChecker,
    Services,
    SongSearcher,
    VideoInfoSource,
    YearSource,
)


def make_song(
    artist: str = "Queen",
    title: str = "Under Pressure",
    year: int = 1981,
    video_id: str = "",
    **extra: Any,
) -> dict[str, Any]:
    song: dict[str, Any] = {
        "artist": artist,
        "title": title,
        "year": year,
        "tags": ["early"],
        "difficulty": 2,
        "video_id": video_id,
        "start_seconds": 30,
        "fallback_url": f"https://music.youtube.com/search?q={artist}+{title}",
    }
    song.update(extra)
    return song


def make_config(tmp_path: Path, **overrides: Any) -> PipelineConfig:
    values: dict[str, Any] = {
        "songs_path": tmp_path / "songs.json",
        "state_path": tmp_path / "pipeline-state.json",
        "report_path": tmp_path / "pipeline-report.md",
        "youtube_api_key": "test-key",
        "region": "DE",
    }
    values.update(overrides)
    return PipelineConfig(**values)


def write_songs(config: PipelineConfig, songs: list[dict[str, Any]]) -> None:
    config.songs_path.write_text(json.dumps(songs, indent=2), encoding="utf-8")


def read_songs(config: PipelineConfig) -> list[dict[str, Any]]:
    loaded: list[dict[str, Any]] = json.loads(config.songs_path.read_text(encoding="utf-8"))
    return loaded


def read_state(config: PipelineConfig) -> dict[str, dict[str, Any]]:
    loaded: dict[str, dict[str, Any]] = json.loads(config.state_path.read_text(encoding="utf-8"))
    return loaded


def read_report(config: PipelineConfig) -> str:
    return config.report_path.read_text(encoding="utf-8")


class FakeYearSource:
    def __init__(self, results: Mapping[str, RecordingInfo | ServiceError | None]) -> None:
        self.results = results
        self.calls: list[str] = []

    def lookup(self, artist: str, title: str) -> RecordingInfo | None:
        key = f"{artist}|{title}"
        self.calls.append(key)
        result = self.results.get(key)
        if isinstance(result, ServiceError):
            raise result
        return result


class FakeSearcher:
    def __init__(self, results: Mapping[str, list[SearchCandidate]]) -> None:
        self.results = results
        self.calls: list[str] = []

    def search(self, artist: str, title: str) -> list[SearchCandidate]:
        key = f"{artist}|{title}"
        self.calls.append(key)
        return list(self.results.get(key, []))


class FakeVideoInfoSource:
    def __init__(
        self,
        infos: Mapping[str, VideoInfo],
        fail_on_call: int | None = None,
    ) -> None:
        self.infos = infos
        self.fail_on_call = fail_on_call
        self.batches: list[list[str]] = []

    def fetch(self, video_ids: list[str]) -> dict[str, VideoInfo]:
        self.batches.append(list(video_ids))
        if self.fail_on_call == len(self.batches):
            raise ServiceUnavailableError("quota exceeded")
        return {vid: self.infos[vid] for vid in video_ids if vid in self.infos}


class FakePlayChecker:
    def __init__(self, results: Mapping[str, PlayResult]) -> None:
        self.results = results
        self.calls: list[str] = []

    def check(self, video_id: str) -> PlayResult:
        self.calls.append(video_id)
        return self.results.get(video_id, PlayResult(status="playing"))


def no_sleep(_seconds: float) -> None:
    return None


def make_services(
    year_source: YearSource | None = None,
    searcher: SongSearcher | None = None,
    video_info: VideoInfoSource | None = None,
    play_checker: PlayChecker | None = None,
    sleeps: list[float] | None = None,
) -> Services:
    recorded = sleeps if sleeps is not None else []
    return Services(
        year_source=year_source,
        searcher=searcher,
        video_info=video_info,
        play_checker=play_checker,
        sleep=recorded.append,
    )
