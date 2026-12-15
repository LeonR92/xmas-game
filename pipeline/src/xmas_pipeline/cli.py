"""Command line: uv run pipeline run [--step years|search|embed|play] [--force]."""

import argparse
import os
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from xmas_pipeline.config import DEFAULT_DATA_DIR, PipelineConfig
from xmas_pipeline.protocols import Services
from xmas_pipeline.runner import STEP_ORDER, run_pipeline


def build_default_services(
    config: PipelineConfig, steps: Sequence[str]
) -> tuple[Services, Callable[[], None]]:
    """Create the real clients, only for the steps that run. Imports stay lazy."""
    import httpx

    services = Services()
    closers: list[Callable[[], None]] = []
    if "years" in steps:
        from xmas_pipeline.adapters.musicbrainz import MusicBrainzClient

        http = httpx.Client(timeout=20.0)
        closers.append(http.close)
        services.year_source = MusicBrainzClient(http)
    if "search" in steps:
        from ytmusicapi import YTMusic

        from xmas_pipeline.adapters.ytmusic import YtMusicSearcher

        services.searcher = YtMusicSearcher(YTMusic())
    if "embed" in steps and config.youtube_api_key:
        from xmas_pipeline.adapters.youtube_data import YouTubeDataClient

        http = httpx.Client(timeout=20.0)
        closers.append(http.close)
        services.video_info = YouTubeDataClient(http, config.youtube_api_key)
    if "play" in steps:
        from xmas_pipeline.adapters.playwright_play import PlaywrightPlayChecker

        checker = PlaywrightPlayChecker(config.play_timeout_seconds)
        closers.append(checker.close)
        services.play_checker = checker

    def close_all() -> None:
        for close in closers:
            close()

    return services, close_all


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pipeline", description="Song pipeline (R13)")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Run all steps or one step")
    run.add_argument("--step", choices=STEP_ORDER, help="Run only this step")
    run.add_argument(
        "--force", action="store_true", help="Check songs again and overwrite video IDs"
    )
    run.add_argument(
        "--data-dir", type=Path, default=DEFAULT_DATA_DIR, help="Folder with songs.json"
    )
    return parser


def main(
    argv: Sequence[str] | None = None,
    services: Services | None = None,
    env: Mapping[str, str] | None = None,
) -> int:
    args = build_parser().parse_args(argv)
    config = PipelineConfig.from_env(args.data_dir, os.environ if env is None else env)
    steps = [args.step] if args.step else list(STEP_ORDER)
    close_all: Callable[[], None] = lambda: None  # noqa: E731
    if services is None:
        services, close_all = build_default_services(config, steps)
    try:
        result = run_pipeline(config, services, steps, force=args.force)
    finally:
        close_all()
    for warning in result.warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    print(f"Done. {result.flagged_count} song(s) need a check. Report: {config.report_path}")
    return result.exit_code


def run_cli() -> None:
    sys.exit(main())
