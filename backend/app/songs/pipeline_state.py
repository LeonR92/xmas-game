"""Read pipeline-state.json (written by the pipeline). Missing or bad data is never fatal."""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class PipelineEntry:
    flags: list[str] = field(default_factory=list)
    needs_check: bool = False
    year_status: str | None = None
    mb_year: int | None = None
    year_diff: int | None = None
    confidence: str | None = None
    embed_status: str | None = None
    play_status: str | None = None


def song_key(artist: str, title: str) -> str:
    return f"{artist}|{title}"


def optional_str(value: Any) -> str | None:
    return value if isinstance(value, str) else None


def optional_int(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def parse_entry(raw: dict[str, Any]) -> PipelineEntry:
    flags = raw.get("flags")
    return PipelineEntry(
        flags=[f for f in flags if isinstance(f, str)] if isinstance(flags, list) else [],
        needs_check=raw.get("needs_check") is True,
        year_status=optional_str(raw.get("year_status")),
        mb_year=optional_int(raw.get("mb_year")),
        year_diff=optional_int(raw.get("year_diff")),
        confidence=optional_str(raw.get("confidence")),
        embed_status=optional_str(raw.get("embed_status")),
        play_status=optional_str(raw.get("play_status")),
    )


def load_pipeline_state(path: Path) -> tuple[dict[str, PipelineEntry], list[str]]:
    """Return the entries and warnings. A missing or invalid file gives no entries."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}, [f"Pipeline state file not found: {path}"]
    except (OSError, ValueError) as error:
        return {}, [f"Pipeline state file cannot be read ({path}): {error}"]
    if not isinstance(raw, dict):
        return {}, [f"Pipeline state file must contain a JSON object: {path}"]
    entries = {k: parse_entry(v) for k, v in raw.items() if isinstance(v, dict)}
    return entries, []


class PipelineStateReader:
    """Reads the state file again only when it changed on disk."""

    def __init__(self, path: Path | None) -> None:
        self.path = path
        self.signature: tuple[int, int] | None = None
        self.entries: dict[str, PipelineEntry] = {}

    def read(self) -> dict[str, PipelineEntry]:
        if self.path is None:
            return {}
        try:
            stat = self.path.stat()
        except OSError:
            self.signature = None
            self.entries = {}
            return {}
        signature = (stat.st_mtime_ns, stat.st_size)
        if signature != self.signature:
            self.entries, _warnings = load_pipeline_state(self.path)
            self.signature = signature
        return self.entries
