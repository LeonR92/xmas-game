"""MusicBrainz web service client (recording search)."""

import time
from collections.abc import Callable
from typing import Any

import httpx

from xmas_pipeline.decisions import artists_match, contains_whole_word, normalize_name
from xmas_pipeline.models import RecordingInfo, ServiceError

SEARCH_URL = "https://musicbrainz.org/ws/2/recording"
USER_AGENT = "xmas-80s-quiz/0.1 ( no-contact )"
MIN_SCORE = 70


def escape_lucene(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def first_year_of(recording: dict[str, Any]) -> int | None:
    date = str(recording.get("first-release-date", ""))
    return int(date[:4]) if len(date) >= 4 and date[:4].isdigit() else None


def credited_names(recording: dict[str, Any]) -> list[str]:
    names: list[str] = []
    for credit in recording.get("artist-credit", []):
        names.append(str(credit.get("name", "")))
        names.append(str(credit.get("artist", {}).get("name", "")))
    return [name for name in names if name]


NOISE_SECONDARY_TYPES = frozenset(
    {"compilation", "live", "remix", "dj-mix", "demo", "mixtape/street"}
)
NOISE_DISAMBIGUATION_WORDS = ("live", "remix", "cover", "karaoke", "demo")
RESULT_LIMIT = "100"
YEAR_RANGE_FILTER = " AND firstreleasedate:[1900 TO 1999]"


def year_of(date: object) -> int | None:
    text = str(date or "")
    return int(text[:4]) if len(text) >= 4 and text[:4].isdigit() else None


def is_noise_disambiguation(recording: dict[str, Any]) -> bool:
    text = str(recording.get("disambiguation", ""))
    return any(contains_whole_word(text, word) for word in NOISE_DISAMBIGUATION_WORDS)


def is_noise_release(release: dict[str, Any]) -> bool:
    types = release.get("release-group", {}).get("secondary-types", [])
    return any(str(kind).lower() in NOISE_SECONDARY_TYPES for kind in types)


def clean_release_year(recording: dict[str, Any]) -> int | None:
    """Earliest release year ignoring compilations, live, remix and DJ-mix release groups.

    None means there is no release information or only noise releases.
    """
    years = [
        year
        for release in recording.get("releases", [])
        if not is_noise_release(release) and (year := year_of(release.get("date"))) is not None
    ]
    return min(years) if years else None


def select_recording(payload: dict[str, Any], artist: str, title: str) -> RecordingInfo | None:
    """Earliest year over all exact title and artist matches, ignoring noise releases.

    A recording that has release data counts with its earliest clean release.
    If no recording has a clean release year, the first release dates are used instead.
    """
    wanted_title = normalize_name(title)
    matches = [
        recording
        for recording in payload.get("recordings", [])
        if int(recording.get("score", 100)) >= MIN_SCORE
        and normalize_name(str(recording.get("title", ""))) == wanted_title
        and artists_match(artist, credited_names(recording))
        and not is_noise_disambiguation(recording)
    ]
    if not matches:
        return None
    clean = [(year, r) for r in matches if (year := clean_release_year(r)) is not None]
    dated = clean or [(year, r) for r in matches if (year := first_year_of(r)) is not None]
    earliest = min(dated, key=lambda pair: pair[0]) if dated else None
    length_source = [earliest[1]] if earliest else []
    length_source += matches
    length_ms = next((r["length"] for r in length_source if r.get("length")), None)
    return RecordingInfo(
        first_year=earliest[0] if earliest else None,
        length_seconds=round(length_ms / 1000) if length_ms else None,
    )


class MusicBrainzClient:
    """Keeps to one request per second and sends a generic User-Agent."""

    def __init__(
        self,
        http: httpx.Client,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        min_interval_seconds: float = 1.0,
    ) -> None:
        self.http = http
        self.sleep = sleep
        self.clock = clock
        self.min_interval_seconds = min_interval_seconds
        self.last_request_at: float | None = None

    def wait_for_turn(self) -> None:
        if self.last_request_at is not None:
            remaining = self.min_interval_seconds - (self.clock() - self.last_request_at)
            if remaining > 0:
                self.sleep(remaining)
        self.last_request_at = self.clock()

    def search(self, query: str) -> dict[str, Any]:
        self.wait_for_turn()
        try:
            response = self.http.get(
                SEARCH_URL,
                params={"query": query, "fmt": "json", "limit": RESULT_LIMIT},
                headers={"User-Agent": USER_AGENT},
            )
        except httpx.HTTPError as error:
            raise ServiceError(type(error).__name__) from error
        if response.status_code != httpx.codes.OK:
            raise ServiceError(f"HTTP {response.status_code}")
        payload: dict[str, Any] = response.json()
        return payload

    def lookup(self, artist: str, title: str) -> RecordingInfo | None:
        """Search up to 1999 first. Search again without the range if that gives no year."""
        query = f'recording:"{escape_lucene(title)}" AND artist:"{escape_lucene(artist)}"'
        info = select_recording(self.search(query + YEAR_RANGE_FILTER), artist, title)
        if info is None or info.first_year is None:
            info = select_recording(self.search(query), artist, title)
        return info
