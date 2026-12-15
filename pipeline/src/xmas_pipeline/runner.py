"""Run the selected steps and write songs.json, pipeline-state.json and the report."""

import copy
from collections.abc import Callable, Sequence

from xmas_pipeline.config import PipelineConfig
from xmas_pipeline.decisions import compute_flags, needs_human_check, song_key
from xmas_pipeline.models import RunResult
from xmas_pipeline.protocols import Services
from xmas_pipeline.report import build_report, flagged_songs
from xmas_pipeline.steps import (
    StepContext,
    run_embed_step,
    run_play_step,
    run_search_step,
    run_years_step,
)
from xmas_pipeline.store import load_songs, load_state, save_songs, save_state

STEP_RUNNERS: dict[str, Callable[[StepContext], None]] = {
    "years": run_years_step,
    "search": run_search_step,
    "embed": run_embed_step,
    "play": run_play_step,
}
STEP_ORDER = tuple(STEP_RUNNERS)


def run_pipeline(
    config: PipelineConfig,
    services: Services,
    steps: Sequence[str] = STEP_ORDER,
    force: bool = False,
) -> RunResult:
    unknown = [step for step in steps if step not in STEP_RUNNERS]
    if unknown:
        raise ValueError(f"Unknown step: {', '.join(unknown)}")
    songs = load_songs(config.songs_path)
    original_songs = copy.deepcopy(songs)
    state = load_state(config.state_path)
    context = StepContext(songs, state, services, config, force)
    try:
        for step in STEP_ORDER:
            if step in steps:
                STEP_RUNNERS[step](context)
    finally:
        for song in songs:
            entry = state.get(song_key(song["artist"], song["title"]))
            if entry is not None:
                entry["flags"] = compute_flags(entry)
                entry["needs_check"] = needs_human_check(entry["flags"])
        save_state(config.state_path, state)
        if songs != original_songs:
            save_songs(config.songs_path, songs)
    config.report_path.write_text(build_report(songs, state, context.warnings), encoding="utf-8")
    return RunResult(
        exit_code=0, warnings=context.warnings, flagged_count=len(flagged_songs(songs, state))
    )
