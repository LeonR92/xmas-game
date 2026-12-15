"""Pure decision functions. No I/O."""

import re
from collections.abc import Iterator, Mapping, Sequence
from typing import Any, Literal

from xmas_pipeline.models import SearchCandidate, VideoInfo

REJECT_KEYWORDS = ("live", "remix", "cover", "karaoke")
LENGTH_TOLERANCE = 0.10

Confidence = Literal["high", "low"]
YearStatus = Literal["match", "mismatch", "not_verified"]


def song_key(artist: str, title: str) -> str:
    return f"{artist}|{title}"


def contains_whole_word(text: str, word: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(word)}(?!\w)", text, re.IGNORECASE) is not None


def find_rejected_keywords(candidate_title: str, original_title: str) -> list[str]:
    """Keywords in the candidate title that the original title does not have."""
    return [
        word
        for word in REJECT_KEYWORDS
        if contains_whole_word(candidate_title, word)
        and not contains_whole_word(original_title, word)
    ]


def normalize_name(text: str) -> str:
    lowered = text.casefold().replace("&", " and ")
    cleaned = re.sub(r"[^\w\s]", " ", lowered)
    words = cleaned.split()
    if words and words[0] == "the":
        words = words[1:]
    return " ".join(words)


def artists_match(song_artist: str, candidate_artists: Sequence[str]) -> bool:
    wanted = normalize_name(song_artist)
    if not wanted:
        return False
    for name in candidate_artists:
        found = normalize_name(name)
        if found and (wanted == found or wanted in found or found in wanted):
            return True
    return False


def titles_match(song_title: str, candidate_title: str) -> bool:
    wanted = normalize_name(song_title)
    found = normalize_name(candidate_title)
    return bool(wanted) and (wanted == found or wanted in found or found in wanted)


def length_within_tolerance(
    candidate_seconds: int | None,
    reference_seconds: int | None,
    tolerance: float = LENGTH_TOLERANCE,
) -> bool:
    if candidate_seconds is None or reference_seconds is None or reference_seconds <= 0:
        return False
    return abs(candidate_seconds - reference_seconds) <= tolerance * reference_seconds


def classify_confidence(
    candidate: SearchCandidate, song_artist: str, reference_seconds: int | None
) -> Confidence:
    """High only for a Topic channel, a matching artist and a length within 10 percent."""
    if (
        candidate.is_topic
        and artists_match(song_artist, candidate.artists)
        and length_within_tolerance(candidate.duration_seconds, reference_seconds)
    ):
        return "high"
    return "low"


def length_gap(candidate_seconds: int | None, reference_seconds: int | None) -> float:
    if candidate_seconds is None or reference_seconds is None or reference_seconds <= 0:
        return 1.0
    return abs(candidate_seconds - reference_seconds) / reference_seconds


def choose_candidate(
    song_artist: str,
    song_title: str,
    candidates: Sequence[SearchCandidate],
    reference_seconds: int | None,
) -> SearchCandidate | None:
    """Drop rejected kinds and wrong titles. Prefer Topic, then artist match, then length."""
    eligible = [
        c
        for c in candidates
        if not find_rejected_keywords(c.title, song_title) and titles_match(song_title, c.title)
    ]
    if not eligible:
        return None
    ranked = sorted(
        enumerate(eligible),
        key=lambda pair: (
            not pair[1].is_topic,
            not artists_match(song_artist, pair[1].artists),
            length_gap(pair[1].duration_seconds, reference_seconds),
            pair[0],
        ),
    )
    return ranked[0][1]


def compare_years(expected: int, found: int | None) -> YearStatus:
    if found is None:
        return "not_verified"
    return "match" if expected == found else "mismatch"


def parse_iso_duration(text: str) -> int | None:
    found = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", text)
    if found is None or not any(found.groups()):
        return None
    hours, minutes, seconds = (int(part or 0) for part in found.groups())
    return hours * 3600 + minutes * 60 + seconds


def region_status(info: VideoInfo, region: str) -> Literal["ok", "region_blocked"]:
    if info.blocked_regions is not None and region in info.blocked_regions:
        return "region_blocked"
    if info.allowed_regions is not None and region not in info.allowed_regions:
        return "region_blocked"
    return "ok"


def chunked(items: Sequence[str], size: int) -> Iterator[list[str]]:
    for start in range(0, len(items), size):
        yield list(items[start : start + size])


YEAR_NOTE_FLAGS = frozenset({"year_mismatch", "year_not_verified", "year_check_failed"})


def needs_human_check(flags: Sequence[str]) -> bool:
    """Year flags are notes that Claude reconciles; only video problems need a person."""
    return any(flag not in YEAR_NOTE_FLAGS for flag in flags)


def compute_flags(entry: Mapping[str, Any]) -> list[str]:
    """All reasons that a song needs a human check, derived from its state entry."""
    flags: list[str] = []
    year_flags = {
        "mismatch": "year_mismatch",
        "not_verified": "year_not_verified",
        "error": "year_check_failed",
    }
    if entry.get("year_status") in year_flags:
        flags.append(year_flags[entry["year_status"]])
    if entry.get("search_status") == "not_found":
        flags.append("no_video_found")
    if entry.get("confidence") == "low":
        flags.append("low_confidence")
    embed_flags = {
        "not_embeddable": "not_embeddable",
        "region_blocked": "region_blocked",
        "video_unavailable": "video_unavailable",
    }
    if entry.get("embed_status") in embed_flags:
        flags.append(embed_flags[entry["embed_status"]])
    if entry.get("play_status") == "error":
        flags.append(f"play_error_{entry.get('play_error_code')}")
    elif entry.get("play_status") == "timeout":
        flags.append("play_timeout")
    return flags
