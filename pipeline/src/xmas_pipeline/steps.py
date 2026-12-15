"""The four pipeline steps. Each one changes songs and state in memory."""

from dataclasses import dataclass, field

from xmas_pipeline.config import PipelineConfig
from xmas_pipeline.decisions import (
    choose_candidate,
    chunked,
    classify_confidence,
    compare_years,
    region_status,
    song_key,
)
from xmas_pipeline.models import (
    RecordingInfo,
    ServiceError,
    ServiceUnavailableError,
)
from xmas_pipeline.protocols import Services
from xmas_pipeline.store import Songs, State

YEAR_CHECKED = {"match", "mismatch", "not_verified"}
EMBED_BATCH_SIZE = 50
RETRY_BASE_DELAY_SECONDS = 5.0  # MusicBrainz answers 503 "busy" at random; wait 5, 10, 20 s
EMBED_RESET_KEYS = (
    "embed_status",
    "embed_video_id",
    "region_checked",
    "play_status",
    "play_error_code",
    "play_video_id",
    "video_length_seconds",
)


@dataclass
class StepContext:
    songs: Songs
    state: State
    services: Services
    config: PipelineConfig
    force: bool
    warnings: list[str] = field(default_factory=list)


def lookup_with_retries(
    context: StepContext, artist: str, title: str
) -> tuple[RecordingInfo | None, str | None]:
    """Return (info, error text). Tries once, then retries with a growing delay."""
    source = context.services.year_source
    assert source is not None
    error_text = ""
    for attempt in range(context.config.retry_count + 1):
        try:
            return source.lookup(artist, title), None
        except ServiceError as error:
            error_text = str(error)
            if attempt < context.config.retry_count:
                context.services.sleep(RETRY_BASE_DELAY_SECONDS * 2**attempt)
    return None, error_text


def run_years_step(context: StepContext) -> None:
    if context.services.year_source is None:
        context.warnings.append("years: no MusicBrainz client available, step skipped.")
        return
    for song in context.songs:
        entry = context.state.setdefault(song_key(song["artist"], song["title"]), {})
        if not context.force and entry.get("year_status") in YEAR_CHECKED:
            continue
        info, error_text = lookup_with_retries(context, song["artist"], song["title"])
        if error_text is not None:
            entry["year_status"] = "error"
            entry["year_error"] = error_text
            continue
        entry.pop("year_error", None)
        found_year = info.first_year if info else None
        entry["year_diff"] = found_year - song["year"] if found_year is not None else None
        entry["year_status"] = compare_years(song["year"], found_year)
        entry["mb_year"] = found_year
        entry["mb_length_seconds"] = info.length_seconds if info else None


def drop_video_results(entry: dict[str, object]) -> None:
    for key in EMBED_RESET_KEYS:
        entry.pop(key, None)


def run_search_step(context: StepContext) -> None:
    searcher = context.services.searcher
    if searcher is None:
        context.warnings.append("search: no YouTube Music client available, step skipped.")
        return
    for song in context.songs:
        if song.get("video_id") and not context.force:
            continue
        entry = context.state.setdefault(song_key(song["artist"], song["title"]), {})
        try:
            candidates = searcher.search(song["artist"], song["title"])
        except ServiceUnavailableError as error:
            context.warnings.append(f"search: stopped, partial results kept ({error}).")
            return
        chosen = choose_candidate(
            song["artist"], song["title"], candidates, entry.get("mb_length_seconds")
        )
        if chosen is None:
            if not song.get("video_id"):
                entry["search_status"] = "not_found"
                entry["confidence"] = None
            continue
        if chosen.video_id != song.get("video_id"):
            drop_video_results(entry)
        song["video_id"] = chosen.video_id
        song["fallback_url"] = f"https://music.youtube.com/watch?v={chosen.video_id}"
        entry["search_status"] = "found"
        entry["confidence"] = classify_confidence(
            chosen, song["artist"], entry.get("mb_length_seconds")
        )


def embed_is_checked(entry: dict[str, object], video_id: str, region: str | None) -> bool:
    if entry.get("embed_video_id") != video_id or entry.get("embed_status") is None:
        return False
    return not (region is not None and entry.get("region_checked") is False)


def run_embed_step(context: StepContext) -> None:
    config = context.config
    if not config.youtube_api_key:
        context.warnings.append(
            "embed: YOUTUBE_API_KEY is not set, embed and region check skipped."
        )
        return
    source = context.services.video_info
    if source is None:
        context.warnings.append("embed: no YouTube Data API client available, step skipped.")
        return
    if config.region is None:
        context.warnings.append("embed: REGION is not set, region check skipped.")
    pending: dict[str, list[dict[str, object]]] = {}
    for song in context.songs:
        video_id = song.get("video_id")
        if not video_id:
            continue
        entry = context.state.setdefault(song_key(song["artist"], song["title"]), {})
        if not context.force and embed_is_checked(entry, video_id, config.region):
            continue
        pending.setdefault(video_id, []).append(entry)
    for batch in chunked(list(pending), EMBED_BATCH_SIZE):
        try:
            infos = source.fetch(batch)
        except ServiceUnavailableError as error:
            context.warnings.append(f"embed: stopped, partial results kept ({error}).")
            return
        for video_id in batch:
            info = infos.get(video_id)
            for entry in pending[video_id]:
                entry["embed_video_id"] = video_id
                entry["region_checked"] = config.region is not None
                if info is None:
                    entry["embed_status"] = "video_unavailable"
                    continue
                entry["video_length_seconds"] = info.duration_seconds
                if not info.embeddable:
                    entry["embed_status"] = "not_embeddable"
                elif config.region is not None:
                    entry["embed_status"] = region_status(info, config.region)
                else:
                    entry["embed_status"] = "ok"


def run_play_step(context: StepContext) -> None:
    checker = context.services.play_checker
    if checker is None:
        context.warnings.append("play: no browser play checker available, step skipped.")
        return
    for song in context.songs:
        video_id = song.get("video_id")
        if not video_id:
            continue
        entry = context.state.setdefault(song_key(song["artist"], song["title"]), {})
        if (
            not context.force
            and entry.get("play_video_id") == video_id
            and entry.get("play_status")
        ):
            continue
        result = checker.check(video_id)
        entry["play_video_id"] = video_id
        entry["play_status"] = result.status
        entry["play_error_code"] = result.error_code
