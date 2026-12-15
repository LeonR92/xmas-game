"""Pure decision functions: keyword reject, confidence, year compare, regions."""

import pytest

from xmas_pipeline.decisions import (
    choose_candidate,
    classify_confidence,
    compare_years,
    compute_flags,
    find_rejected_keywords,
    length_within_tolerance,
    parse_iso_duration,
    region_status,
)
from xmas_pipeline.models import SearchCandidate, VideoInfo


def candidate(
    title: str = "Under Pressure",
    artists: tuple[str, ...] = ("Queen",),
    seconds: int | None = 248,
    is_topic: bool = True,
    video_id: str = "vid00000001",
) -> SearchCandidate:
    return SearchCandidate(
        video_id=video_id,
        title=title,
        artists=artists,
        duration_seconds=seconds,
        is_topic=is_topic,
    )


@pytest.mark.parametrize(
    ("candidate_title", "expected"),
    [
        ("Under Pressure (Live at Wembley)", ["live"]),
        ("Under Pressure - REMIX", ["remix"]),
        ("Under Pressure (Karaoke Version)", ["karaoke"]),
        ("Under Pressure (Cover)", ["cover"]),
        ("Under Pressure Covers", []),
        ("Under Pressure (Alive)", []),
        ("Under Pressure", []),
    ],
)
def test_keyword_rejection_is_whole_word_and_case_insensitive(
    candidate_title: str, expected: list[str]
) -> None:
    assert find_rejected_keywords(candidate_title, "Under Pressure") == expected


def test_keyword_in_original_title_is_not_rejected() -> None:
    assert find_rejected_keywords("Live and Let Die", "Live and Let Die") == []
    assert find_rejected_keywords("Live and Let Die (Remix)", "Live and Let Die") == ["remix"]


def test_length_tolerance_is_ten_percent() -> None:
    assert length_within_tolerance(270, 250)
    assert not length_within_tolerance(276, 250)
    assert length_within_tolerance(225, 250)
    assert not length_within_tolerance(None, 250)
    assert not length_within_tolerance(250, None)


def test_confidence_high_needs_topic_artist_and_length() -> None:
    assert classify_confidence(candidate(), "Queen", 250) == "high"
    assert classify_confidence(candidate(is_topic=False), "Queen", 250) == "low"
    assert classify_confidence(candidate(artists=("Someone Else",)), "Queen", 250) == "low"
    assert classify_confidence(candidate(seconds=400), "Queen", 250) == "low"
    assert classify_confidence(candidate(), "Queen", None) == "low"


def test_choose_prefers_topic_and_rejects_bad_kinds() -> None:
    video = candidate(is_topic=False, video_id="video000001")
    live = candidate(title="Under Pressure (Live)", video_id="live0000001")
    topic = candidate(video_id="topic000001")
    chosen = choose_candidate("Queen", "Under Pressure", [live, video, topic], 250)
    assert chosen is not None
    assert chosen.video_id == "topic000001"


def test_choose_returns_none_when_everything_is_rejected() -> None:
    live = candidate(title="Under Pressure (Live)")
    assert choose_candidate("Queen", "Under Pressure", [live], 250) is None


@pytest.mark.parametrize(
    ("expected", "found", "status"),
    [
        (1981, 1981, "match"),
        (1981, 1982, "mismatch"),
        (1981, 1980, "mismatch"),
        (1981, None, "not_verified"),
    ],
)
def test_compare_years(expected: int, found: int | None, status: str) -> None:
    assert compare_years(expected, found) == status


def test_parse_iso_duration() -> None:
    assert parse_iso_duration("PT3M45S") == 225
    assert parse_iso_duration("PT1H2M3S") == 3723
    assert parse_iso_duration("PT45S") == 45
    assert parse_iso_duration("bogus") is None


def test_region_status() -> None:
    blocked = VideoInfo(embeddable=True, blocked_regions=frozenset({"DE"}))
    allowed = VideoInfo(embeddable=True, allowed_regions=frozenset({"US"}))
    free = VideoInfo(embeddable=True)
    assert region_status(blocked, "DE") == "region_blocked"
    assert region_status(blocked, "US") == "ok"
    assert region_status(allowed, "DE") == "region_blocked"
    assert region_status(allowed, "US") == "ok"
    assert region_status(free, "DE") == "ok"


def test_compute_flags_clean_and_dirty() -> None:
    assert compute_flags({"year_status": "match", "confidence": "high"}) == []
    flags = compute_flags(
        {
            "year_status": "mismatch",
            "confidence": "low",
            "embed_status": "not_embeddable",
            "play_status": "error",
            "play_error_code": 150,
        }
    )
    assert flags == ["year_mismatch", "low_confidence", "not_embeddable", "play_error_150"]
