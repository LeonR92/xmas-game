"""Pipeline settings."""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[3] / "data"


@dataclass(frozen=True)
class PipelineConfig:
    songs_path: Path
    state_path: Path
    report_path: Path
    youtube_api_key: str | None = None
    region: str | None = None
    retry_count: int = 3
    play_timeout_seconds: float = 20.0

    @classmethod
    def from_env(cls, data_dir: Path, env: Mapping[str, str]) -> "PipelineConfig":
        """Build the settings from YOUTUBE_API_KEY and REGION. Blank counts as missing."""
        key = env.get("YOUTUBE_API_KEY", "").strip() or None
        region = env.get("REGION", "").strip().upper() or None
        return cls(
            songs_path=data_dir / "songs.json",
            state_path=data_dir / "pipeline-state.json",
            report_path=data_dir / "pipeline-report.md",
            youtube_api_key=key,
            region=region,
        )
