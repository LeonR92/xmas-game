"""T35 to T40: pipeline integration tests with injected fakes."""

from pathlib import Path

import pytest
from fakes import (
    FakePlayChecker,
    FakeSearcher,
    FakeVideoInfoSource,
    FakeYearSource,
    make_config,
    make_services,
    make_song,
    read_report,
    read_songs,
    read_state,
    write_songs,
)

from xmas_pipeline.models import (
    PlayResult,
    RecordingInfo,
    SearchCandidate,
    ServiceError,
    ServiceUnavailableError,
    VideoInfo,
)
from xmas_pipeline.runner import run_pipeline


def topic(video_id: str, title: str, artist: str = "Queen", seconds: int = 248) -> SearchCandidate:
    return SearchCandidate(
        video_id=video_id, title=title, artists=(artist,), duration_seconds=seconds, is_topic=True
    )


def plain_video(video_id: str, title: str, artist: str = "Queen") -> SearchCandidate:
    return SearchCandidate(
        video_id=video_id, title=title, artists=(artist,), duration_seconds=248, is_topic=False
    )


# ---------------------------------------------------------------- T35 years


def year_fixture(tmp_path: Path) -> tuple[FakeYearSource, list[float]]:
    config = make_config(tmp_path)
    write_songs(
        config,
        [
            make_song("A", "Fine Song", 1984),
            make_song("B", "Off By One", 1985),
            make_song("C", "No Result", 1986),
            make_song("D", "Broken Service", 1987),
        ],
    )
    source = FakeYearSource(
        {
            "A|Fine Song": RecordingInfo(first_year=1984, length_seconds=200),
            "B|Off By One": RecordingInfo(first_year=1984, length_seconds=200),
            "C|No Result": None,
            "D|Broken Service": ServiceError("boom"),
        }
    )
    return source, []


def test_t35_years_match_mismatch_missing_and_error(tmp_path: Path) -> None:
    source, sleeps = year_fixture(tmp_path)
    config = make_config(tmp_path)
    result = run_pipeline(config, make_services(year_source=source, sleeps=sleeps), ["years"])

    state = read_state(config)
    assert state["A|Fine Song"]["year_status"] == "match"
    assert state["B|Off By One"]["year_status"] == "mismatch"
    assert state["B|Off By One"]["mb_year"] == 1984
    assert state["C|No Result"]["year_status"] == "not_verified"
    assert state["D|Broken Service"]["year_status"] == "error"
    assert state["A|Fine Song"]["needs_check"] is False
    # Year results are notes for Claude to reconcile, not a human check (user decision D21).
    assert state["B|Off By One"]["needs_check"] is False
    assert state["C|No Result"]["needs_check"] is False
    assert state["D|Broken Service"]["needs_check"] is False
    assert state["B|Off By One"]["flags"] == ["year_mismatch"]
    assert state["A|Fine Song"]["mb_length_seconds"] == 200

    report = read_report(config)
    assert "Off By One" in report
    assert "No Result" in report
    assert "Broken Service" in report
    assert "year_mismatch" in report
    assert "year_not_verified" in report
    assert "year_check_failed" in report
    assert "Fine Song" not in report
    assert result.exit_code == 0


def test_t35_service_error_retries_three_times_then_lists(tmp_path: Path) -> None:
    source, sleeps = year_fixture(tmp_path)
    config = make_config(tmp_path)
    run_pipeline(config, make_services(year_source=source, sleeps=sleeps), ["years"])
    assert source.calls.count("D|Broken Service") == 4  # first try plus 3 retries
    assert len(sleeps) == 3


def test_t35_years_does_not_touch_songs_json(tmp_path: Path) -> None:
    source, sleeps = year_fixture(tmp_path)
    config = make_config(tmp_path)
    before = config.songs_path.read_text(encoding="utf-8")
    run_pipeline(config, make_services(year_source=source, sleeps=sleeps), ["years"])
    assert config.songs_path.read_text(encoding="utf-8") == before


def test_t35_rerun_skips_checked_songs_unless_force(tmp_path: Path) -> None:
    source, sleeps = year_fixture(tmp_path)
    config = make_config(tmp_path)
    services = make_services(year_source=source, sleeps=sleeps)
    run_pipeline(config, services, ["years"])
    first_calls = list(source.calls)

    run_pipeline(config, services, ["years"])
    # Only the song with a service error is checked again.
    assert source.calls[len(first_calls) :].count("A|Fine Song") == 0
    assert source.calls[len(first_calls) :].count("B|Off By One") == 0
    assert source.calls[len(first_calls) :].count("C|No Result") == 0
    assert "D|Broken Service" in source.calls[len(first_calls) :]

    before_force = len(source.calls)
    run_pipeline(config, services, ["years"], force=True)
    assert source.calls[before_force:].count("A|Fine Song") == 1


# --------------------------------------------------------------- T36 search


def test_t36_search_prefers_topic_and_rejects_bad_kinds(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    write_songs(config, [make_song("Queen", "Under Pressure", 1981)])
    searcher = FakeSearcher(
        {
            "Queen|Under Pressure": [
                topic("live0000001", "Under Pressure (Live)"),
                topic("remix000001", "Under Pressure - Remix"),
                topic("cover000001", "Under Pressure (Cover)"),
                topic("karaoke0001", "Under Pressure (Karaoke Version)"),
                plain_video("video000001", "Under Pressure"),
                topic("topic000001", "Under Pressure"),
            ]
        }
    )
    years = FakeYearSource({"Queen|Under Pressure": RecordingInfo(1981, 248)})
    run_pipeline(config, make_services(year_source=years, searcher=searcher), ["years", "search"])

    song = read_songs(config)[0]
    assert song["video_id"] == "topic000001"
    assert song["fallback_url"] == "https://music.youtube.com/watch?v=topic000001"
    state = read_state(config)["Queen|Under Pressure"]
    assert state["confidence"] == "high"
    assert state["needs_check"] is False


def test_t36_only_rejected_kinds_gives_no_video(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    original = make_song("Queen", "Under Pressure", 1981)
    write_songs(config, [original])
    searcher = FakeSearcher(
        {"Queen|Under Pressure": [topic("live0000001", "Under Pressure (Live)")]}
    )
    run_pipeline(config, make_services(searcher=searcher), ["search"])

    song = read_songs(config)[0]
    assert song["video_id"] == ""
    assert song["fallback_url"] == original["fallback_url"]
    state = read_state(config)["Queen|Under Pressure"]
    assert "no_video_found" in state["flags"]
    assert "Under Pressure" in read_report(config)


def test_t36_low_confidence_is_written_and_listed(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    write_songs(config, [make_song("Queen", "Under Pressure", 1981)])
    searcher = FakeSearcher(
        {"Queen|Under Pressure": [plain_video("video000001", "Under Pressure")]}
    )
    run_pipeline(config, make_services(searcher=searcher), ["search"])

    assert read_songs(config)[0]["video_id"] == "video000001"
    state = read_state(config)["Queen|Under Pressure"]
    assert state["confidence"] == "low"
    assert state["flags"] == ["low_confidence"]
    assert state["needs_check"] is True
    assert "low_confidence" in read_report(config)


def test_t36_never_overwrites_user_video_id_without_force(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    write_songs(config, [make_song("Queen", "Under Pressure", 1981, video_id="mine0000001")])
    searcher = FakeSearcher({"Queen|Under Pressure": [topic("topic000001", "Under Pressure")]})
    services = make_services(searcher=searcher)

    run_pipeline(config, services, ["search"])
    assert read_songs(config)[0]["video_id"] == "mine0000001"
    assert searcher.calls == []

    run_pipeline(config, services, ["search"], force=True)
    assert read_songs(config)[0]["video_id"] == "topic000001"


def test_t36_search_outage_stops_step_and_warns(tmp_path: Path) -> None:
    class Failing:
        def search(self, artist: str, title: str) -> list[SearchCandidate]:
            raise ServiceUnavailableError("offline")

    config = make_config(tmp_path)
    write_songs(config, [make_song("Queen", "Under Pressure", 1981)])
    services = make_services(searcher=Failing())
    result = run_pipeline(config, services, ["search"])
    assert result.exit_code == 0
    assert any("search" in warning.lower() for warning in result.warnings)


# ---------------------------------------------------------- T37 embed/region


def embed_songs(config_path: Path) -> None:
    write_songs(
        make_config(config_path),
        [
            make_song("A", "Blocked Embed", video_id="notembed001"),
            make_song("B", "Region Blocked", video_id="regblock001"),
            make_song("C", "Not Allowed List", video_id="allowlist01"),
            make_song("D", "Fine", video_id="fine0000001"),
            make_song("E", "Gone", video_id="gone0000001"),
        ],
    )


EMBED_INFOS = {
    "notembed001": VideoInfo(embeddable=False, duration_seconds=200),
    "regblock001": VideoInfo(embeddable=True, blocked_regions=frozenset({"DE"})),
    "allowlist01": VideoInfo(embeddable=True, allowed_regions=frozenset({"US"})),
    "fine0000001": VideoInfo(
        embeddable=True, allowed_regions=frozenset({"DE", "US"}), duration_seconds=240
    ),
}


def test_t37_embed_and_region_marks_failed_songs(tmp_path: Path) -> None:
    embed_songs(tmp_path)
    config = make_config(tmp_path)
    api = FakeVideoInfoSource(EMBED_INFOS)
    run_pipeline(config, make_services(video_info=api), ["embed"])

    state = read_state(config)
    assert state["A|Blocked Embed"]["embed_status"] == "not_embeddable"
    assert state["B|Region Blocked"]["embed_status"] == "region_blocked"
    assert state["C|Not Allowed List"]["embed_status"] == "region_blocked"
    assert state["D|Fine"]["embed_status"] == "ok"
    assert state["D|Fine"]["video_length_seconds"] == 240
    assert state["E|Gone"]["embed_status"] == "video_unavailable"
    assert state["D|Fine"]["needs_check"] is False
    assert state["A|Blocked Embed"]["needs_check"] is True
    assert "not_embeddable" in read_report(config)
    assert "region_blocked" in read_report(config)


def test_t37_ids_are_sent_in_batches_of_50(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    songs = [make_song(f"Artist {i}", f"Song {i}", video_id=f"vid{i:08d}") for i in range(120)]
    write_songs(config, songs)
    api = FakeVideoInfoSource({s["video_id"]: VideoInfo(embeddable=True) for s in songs})
    run_pipeline(config, make_services(video_info=api), ["embed"])
    assert [len(batch) for batch in api.batches] == [50, 50, 20]


def test_t37_quota_error_stops_step_keeps_partial_and_warns(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    songs = [make_song(f"Artist {i}", f"Song {i}", video_id=f"vid{i:08d}") for i in range(120)]
    write_songs(config, songs)
    api = FakeVideoInfoSource(
        {s["video_id"]: VideoInfo(embeddable=True) for s in songs}, fail_on_call=2
    )
    result = run_pipeline(config, make_services(video_info=api), ["embed"])

    state = read_state(config)
    assert len(api.batches) == 2
    checked = [k for k, v in state.items() if v.get("embed_status") == "ok"]
    assert len(checked) == 50
    assert result.exit_code == 0
    assert any("embed" in warning.lower() for warning in result.warnings)


# ----------------------------------------------------------------- T38 play


def test_t38_play_error_marks_the_song(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    write_songs(
        config,
        [
            make_song("X", "Bad", video_id="badvideo001"),
            make_song("Y", "Good", video_id="goodvideo01"),
            make_song("Z", "Slow", video_id="slowvideo01"),
            make_song("W", "NoVideo"),
        ],
    )
    player = FakePlayChecker(
        {
            "badvideo001": PlayResult(status="error", error_code=101),
            "slowvideo01": PlayResult(status="timeout"),
        }
    )
    run_pipeline(config, make_services(play_checker=player), ["play"])

    state = read_state(config)
    assert state["X|Bad"]["play_status"] == "error"
    assert state["X|Bad"]["play_error_code"] == 101
    assert state["X|Bad"]["flags"] == ["play_error_101"]
    assert state["Y|Good"]["play_status"] == "playing"
    assert state["Y|Good"]["needs_check"] is False
    assert state["Z|Slow"]["flags"] == ["play_timeout"]
    assert "W|NoVideo" not in state or "play_status" not in state["W|NoVideo"]
    assert player.calls == ["badvideo001", "goodvideo01", "slowvideo01"]


def test_t38_rerun_skips_checked_unless_force(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    write_songs(config, [make_song("Y", "Good", video_id="goodvideo01")])
    player = FakePlayChecker({})
    services = make_services(play_checker=player)
    run_pipeline(config, services, ["play"])
    run_pipeline(config, services, ["play"])
    assert player.calls == ["goodvideo01"]
    run_pipeline(config, services, ["play"], force=True)
    assert player.calls == ["goodvideo01", "goodvideo01"]


# ---------------------------------------------------------------- T39 output


def test_t39_mixed_run_updates_songs_keeps_fields_and_reports_flagged(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    write_songs(
        config,
        [
            make_song("Queen", "Under Pressure", 1981, extra_note="keep me"),
            make_song("Wham!", "Last Christmas", 1984, tags=["christmas", "mid"]),
        ],
    )
    years = FakeYearSource(
        {
            "Queen|Under Pressure": RecordingInfo(1981, 248),
            "Wham!|Last Christmas": RecordingInfo(1986, 267),
        }
    )
    searcher = FakeSearcher(
        {
            "Queen|Under Pressure": [topic("topic000001", "Under Pressure")],
            "Wham!|Last Christmas": [topic("topic000002", "Last Christmas", "Wham!", 267)],
        }
    )
    api = FakeVideoInfoSource(
        {
            "topic000001": VideoInfo(embeddable=True),
            "topic000002": VideoInfo(embeddable=True),
        }
    )
    player = FakePlayChecker({"topic000002": PlayResult(status="error", error_code=150)})
    result = run_pipeline(
        config,
        make_services(year_source=years, searcher=searcher, video_info=api, play_checker=player),
    )

    songs = read_songs(config)
    assert songs[0]["extra_note"] == "keep me"
    assert songs[0]["video_id"] == "topic000001"
    assert songs[1]["tags"] == ["christmas", "mid"]
    assert songs[1]["year"] == 1984
    assert songs[1]["difficulty"] == 2
    assert songs[1]["start_seconds"] == 30

    report = read_report(config)
    assert "Last Christmas" in report
    assert "year_mismatch" in report
    assert "play_error_150" in report
    assert "Under Pressure" not in report
    assert result.exit_code == 0
    assert result.flagged_count == 1


def test_t39_clean_run_reports_nothing_to_check(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    write_songs(config, [make_song("Queen", "Under Pressure", 1981)])
    years = FakeYearSource({"Queen|Under Pressure": RecordingInfo(1981, 248)})
    searcher = FakeSearcher({"Queen|Under Pressure": [topic("topic000001", "Under Pressure")]})
    api = FakeVideoInfoSource({"topic000001": VideoInfo(embeddable=True)})
    player = FakePlayChecker({})
    result = run_pipeline(
        config,
        make_services(year_source=years, searcher=searcher, video_info=api, play_checker=player),
    )
    assert result.flagged_count == 0
    report = read_report(config)
    assert "No songs need a check" in report
    assert read_state(config)["Queen|Under Pressure"]["needs_check"] is False


# ------------------------------------------------------------ T40 missing key


def test_t40_missing_api_key_skips_embed_and_runs_others(tmp_path: Path) -> None:
    config = make_config(tmp_path, youtube_api_key=None)
    write_songs(config, [make_song("Queen", "Under Pressure", 1981, video_id="topic000001")])
    years = FakeYearSource({"Queen|Under Pressure": RecordingInfo(1981, 248)})
    api = FakeVideoInfoSource({"topic000001": VideoInfo(embeddable=False)})
    player = FakePlayChecker({})
    result = run_pipeline(
        config, make_services(year_source=years, video_info=api, play_checker=player)
    )

    assert api.batches == []
    assert years.calls == ["Queen|Under Pressure"]
    assert player.calls == ["topic000001"]
    assert any("YOUTUBE_API_KEY" in warning for warning in result.warnings)
    assert "YOUTUBE_API_KEY" in read_report(config)
    assert result.exit_code == 0
    assert "embed_status" not in read_state(config)["Queen|Under Pressure"]


def test_t40_missing_region_skips_region_check_with_warning(tmp_path: Path) -> None:
    config = make_config(tmp_path, region=None)
    write_songs(config, [make_song("B", "Region Blocked", video_id="regblock001")])
    api = FakeVideoInfoSource(EMBED_INFOS)
    result = run_pipeline(config, make_services(video_info=api), ["embed"])
    assert any("REGION" in warning for warning in result.warnings)
    state = read_state(config)["B|Region Blocked"]
    assert state["embed_status"] == "ok"
    assert state["region_checked"] is False


def test_t40_missing_service_for_step_is_skipped_with_warning(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    write_songs(config, [make_song()])
    result = run_pipeline(config, make_services(), ["years"])
    assert result.exit_code == 0
    assert result.warnings


@pytest.mark.parametrize("step", ["years", "search", "embed", "play"])
def test_steps_run_alone_on_empty_list(tmp_path: Path, step: str) -> None:
    config = make_config(tmp_path)
    write_songs(config, [])
    result = run_pipeline(config, make_services(), [step])
    assert result.exit_code == 0


def test_t35_year_difference_is_stored_and_error_reason_kept(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    write_songs(
        config,
        [
            make_song("A", "Off By One", 1985),
            make_song("B", "Off By Many", 1980),
            make_song("C", "Broken Service", 1987),
        ],
    )
    source = FakeYearSource(
        {
            "A|Off By One": RecordingInfo(1986, 200),
            "B|Off By Many": RecordingInfo(1976, 200),
            "C|Broken Service": ServiceError("HTTP 503"),
        }
    )
    run_pipeline(config, make_services(year_source=source), ["years"])
    state = read_state(config)
    assert state["A|Off By One"]["year_diff"] == 1
    assert state["B|Off By Many"]["year_diff"] == -4
    assert state["C|Broken Service"]["year_error"] == "HTTP 503"


def test_t35_report_lists_differences_of_two_or_more_first(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    write_songs(
        config,
        [
            make_song("A", "Small", 1985),
            make_song("B", "Huge", 1980),
            make_song("C", "Medium", 1984),
            make_song("D", "Unknown", 1984),
        ],
    )
    source = FakeYearSource(
        {
            "A|Small": RecordingInfo(1986, 200),
            "B|Huge": RecordingInfo(1998, 200),
            "C|Medium": RecordingInfo(1982, 200),
            "D|Unknown": None,
        }
    )
    run_pipeline(config, make_services(year_source=source), ["years"])
    report = read_report(config)
    order = [report.index(name) for name in ("Huge", "Medium", "Small", "Unknown")]
    assert order == sorted(order)


def test_t35_retry_delay_grows(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    write_songs(config, [make_song("D", "Broken Service", 1987)])
    source = FakeYearSource({"D|Broken Service": ServiceError("HTTP 503")})
    sleeps: list[float] = []
    run_pipeline(config, make_services(year_source=source, sleeps=sleeps), ["years"])
    assert len(sleeps) == 3
    assert sleeps == sorted(sleeps)
    assert len(set(sleeps)) == 3
    assert sleeps[0] >= 5
