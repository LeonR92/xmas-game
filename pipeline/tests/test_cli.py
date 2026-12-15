"""CLI behavior: step selection, exit codes."""

from pathlib import Path

import pytest
from fakes import (
    FakeVideoInfoSource,
    FakeYearSource,
    make_config,
    make_services,
    make_song,
    read_state,
    write_songs,
)

from xmas_pipeline.cli import main
from xmas_pipeline.models import RecordingInfo, VideoInfo


def test_cli_runs_selected_step_and_returns_zero(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    write_songs(config, [make_song("Queen", "Under Pressure", 1981)])
    source = FakeYearSource({"Queen|Under Pressure": RecordingInfo(1982, 248)})
    code = main(
        ["run", "--step", "years", "--data-dir", str(tmp_path)],
        services=make_services(year_source=source),
        env={},
    )
    assert code == 0
    assert read_state(config)["Queen|Under Pressure"]["year_status"] == "mismatch"


def test_cli_rejects_unknown_step(tmp_path: Path) -> None:
    with pytest.raises(SystemExit) as info:
        main(
            ["run", "--step", "bogus", "--data-dir", str(tmp_path)],
            services=make_services(),
            env={},
        )
    assert info.value.code == 2


def test_cli_crash_propagates(tmp_path: Path) -> None:
    class Crashing:
        def lookup(self, artist: str, title: str) -> RecordingInfo | None:
            raise RuntimeError("bug")

    config = make_config(tmp_path)
    write_songs(config, [make_song()])
    with pytest.raises(RuntimeError):
        main(
            ["run", "--step", "years", "--data-dir", str(tmp_path)],
            services=make_services(year_source=Crashing()),
            env={},
        )


def test_cli_reads_api_key_and_region_from_env(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    write_songs(config, [make_song("A", "Blocked", video_id="abcdefghijk")])
    api = FakeVideoInfoSource(
        {"abcdefghijk": VideoInfo(embeddable=True, blocked_regions=frozenset({"DE"}))}
    )
    code = main(
        ["run", "--step", "embed", "--data-dir", str(tmp_path)],
        services=make_services(video_info=api),
        env={"YOUTUBE_API_KEY": "k", "REGION": "de"},
    )
    assert code == 0
    assert read_state(config)["A|Blocked"]["embed_status"] == "region_blocked"
