"""Adapter parsing with mocked HTTP transports and fake clients. No real network."""

import json
from typing import Any

import httpx
import pytest

from xmas_pipeline.adapters.musicbrainz import MusicBrainzClient, select_recording
from xmas_pipeline.adapters.playwright_play import build_player_page
from xmas_pipeline.adapters.youtube_data import YouTubeDataClient
from xmas_pipeline.adapters.ytmusic import YtMusicSearcher
from xmas_pipeline.models import ServiceError, ServiceUnavailableError

MB_PAYLOAD: dict[str, Any] = {
    "recordings": [
        {
            "score": 100,
            "title": "Under Pressure",
            "length": 248000,
            "first-release-date": "1981-10-26",
            "artist-credit": [{"name": "Queen & David Bowie", "artist": {"name": "Queen"}}],
        },
        {
            "score": 100,
            "title": "Under Pressure",
            "length": 240000,
            "first-release-date": "1982-01-01",
            "artist-credit": [{"name": "Queen", "artist": {"name": "Queen"}}],
        },
        {
            "score": 100,
            "title": "Under Pressure (live)",
            "length": 250000,
            "first-release-date": "1979-01-01",
            "artist-credit": [{"name": "Queen", "artist": {"name": "Queen"}}],
        },
        {
            "score": 100,
            "title": "Under Pressure",
            "first-release-date": "1970-01-01",
            "artist-credit": [{"name": "Other Band", "artist": {"name": "Other Band"}}],
        },
    ]
}


def test_select_recording_uses_earliest_matching_year() -> None:
    info = select_recording(MB_PAYLOAD, "Queen", "Under Pressure")
    assert info is not None
    assert info.first_year == 1981
    assert info.length_seconds == 248


def test_select_recording_none_when_nothing_matches() -> None:
    assert select_recording({"recordings": []}, "Queen", "Nope") is None


def test_musicbrainz_client_sends_user_agent_and_parses() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=MB_PAYLOAD)

    http = httpx.Client(transport=httpx.MockTransport(handler))
    waits: list[float] = []
    client = MusicBrainzClient(http, sleep=waits.append, clock=lambda: 0.0)
    assert client.lookup("Queen", "Under Pressure") is not None
    assert client.lookup("Queen", "Under Pressure") is not None
    assert seen[0].headers["User-Agent"] == "xmas-80s-quiz/0.1 ( no-contact )"
    assert seen[0].url.params["fmt"] == "json"
    assert waits  # second call waited for the 1 request per second limit


def test_musicbrainz_client_maps_http_errors() -> None:
    http = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(503)))
    client = MusicBrainzClient(http, sleep=lambda s: None, clock=lambda: 0.0)
    with pytest.raises(ServiceError):
        client.lookup("Queen", "Under Pressure")


def test_youtube_data_client_parses_status_and_region() -> None:
    body = {
        "items": [
            {
                "id": "aaaaaaaaaaa",
                "status": {"embeddable": False},
                "contentDetails": {"duration": "PT4M8S", "regionRestriction": {"blocked": ["DE"]}},
            },
            {
                "id": "bbbbbbbbbbb",
                "status": {"embeddable": True},
                "contentDetails": {"duration": "PT3M", "regionRestriction": {"allowed": ["US"]}},
            },
        ]
    }
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=body)

    client = YouTubeDataClient(httpx.Client(transport=httpx.MockTransport(handler)), "secret-key")
    infos = client.fetch(["aaaaaaaaaaa", "bbbbbbbbbbb"])
    assert infos["aaaaaaaaaaa"].embeddable is False
    assert infos["aaaaaaaaaaa"].blocked_regions == frozenset({"DE"})
    assert infos["aaaaaaaaaaa"].duration_seconds == 248
    assert infos["bbbbbbbbbbb"].allowed_regions == frozenset({"US"})
    assert seen[0].url.params["part"] == "status,contentDetails"


def test_youtube_data_client_quota_error_hides_key() -> None:
    http = httpx.Client(
        transport=httpx.MockTransport(
            lambda r: httpx.Response(403, json={"error": {"errors": [{"reason": "quotaExceeded"}]}})
        )
    )
    client = YouTubeDataClient(http, "secret-key")
    with pytest.raises(ServiceUnavailableError) as info:
        client.fetch(["aaaaaaaaaaa"])
    assert "secret-key" not in str(info.value)


class FakeYtMusic:
    def __init__(self) -> None:
        self.filters: list[str | None] = []

    def search(
        self, query: str, filter: str | None = None, limit: int = 20
    ) -> list[dict[str, Any]]:
        self.filters.append(filter)
        if filter == "songs":
            return [
                {
                    "resultType": "song",
                    "videoId": "songvideo01",
                    "title": "Under Pressure",
                    "artists": [{"name": "Queen"}],
                    "duration_seconds": 248,
                }
            ]
        return [
            {
                "resultType": "video",
                "videoId": "plainvideo1",
                "title": "Under Pressure",
                "artists": [{"name": "Queen"}],
                "duration_seconds": 250,
            }
        ]


def test_ytmusic_searcher_maps_songs_to_topic_candidates() -> None:
    fake = FakeYtMusic()
    candidates = YtMusicSearcher(fake).search("Queen", "Under Pressure")
    assert fake.filters[0] == "songs"
    assert candidates[0].is_topic is True
    assert candidates[0].video_id == "songvideo01"
    assert any(not c.is_topic for c in candidates)


def test_player_page_contains_error_codes_and_video_id() -> None:
    html = build_player_page("abcdefghijk")
    assert "abcdefghijk" in html
    assert "onError" in html
    assert "iframe_api" in html
    assert json.dumps("abcdefghijk") in html


def release(date: str, secondary: list[str] | None = None) -> dict[str, Any]:
    group: dict[str, Any] = {"primary-type": "Album"}
    if secondary:
        group["secondary-types"] = secondary
    return {"date": date, "release-group": group}


def recording(
    year: str,
    releases: list[dict[str, Any]] | None = None,
    title: str = "Don\N{RIGHT SINGLE QUOTATION MARK}t Stop Believin\N{RIGHT SINGLE QUOTATION MARK}",
    disambiguation: str = "",
    length: int = 250000,
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "score": 100,
        "title": title,
        "length": length,
        "first-release-date": year,
        "artist-credit": [{"name": "Journey", "artist": {"name": "Journey"}}],
        "disambiguation": disambiguation,
    }
    if releases is not None:
        item["releases"] = releases
    return item


COMPILATION_NOISE: dict[str, Any] = {
    "recordings": [
        recording("1998", [release("1998", ["Compilation"]), release("2009", ["Compilation"])]),
        recording("1979", [release("1979", ["Live"])], disambiguation="live, 1979-05-01"),
        recording("2001", [release("2001")], length=300000),
        recording(
            "1981",
            [
                release("1998", ["Compilation"]),
                release("1981-10"),
                release("1988", ["Compilation"]),
            ],
            length=251000,
        ),
        recording("1975", [release("1975", ["Compilation"])], title="Something Else"),
    ]
}


def test_compilation_and_live_noise_does_not_hide_the_original_year() -> None:
    info = select_recording(COMPILATION_NOISE, "Journey", "Don't Stop Believin'")
    assert info is not None
    assert info.first_year == 1981
    assert info.length_seconds == 251


def test_recording_with_only_compilation_releases_is_ignored_when_a_clean_one_exists() -> None:
    payload = {
        "recordings": [
            recording("1970", [release("1970", ["Compilation"])]),
            recording("1983", [release("1983")]),
        ]
    }
    info = select_recording(payload, "Journey", "Don't Stop Believin'")
    assert info is not None
    assert info.first_year == 1983


def test_falls_back_to_first_release_date_when_every_release_is_noise() -> None:
    payload = {"recordings": [recording("1998", [release("1998", ["Compilation"])])]}
    info = select_recording(payload, "Journey", "Don't Stop Believin'")
    assert info is not None
    assert info.first_year == 1998


def test_lookup_query_is_escaped_and_restricted_to_years_up_to_1999() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.params["query"])
        return httpx.Response(200, json=COMPILATION_NOISE)

    http = httpx.Client(transport=httpx.MockTransport(handler))
    client = MusicBrainzClient(http, sleep=lambda s: None, clock=lambda: 0.0)
    client.lookup("AC/DC", 'Say "Hi" \\ (Part 1) & 2')
    assert seen[0] == (
        'recording:"Say \\"Hi\\" \\\\ (Part 1) & 2" AND artist:"AC/DC"'
        " AND firstreleasedate:[1900 TO 1999]"
    )
    assert httpx.URL("https://x/?limit=100").params["limit"] == "100"


def test_lookup_retries_without_year_range_when_nothing_matches() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if "firstreleasedate" in request.url.params["query"]:
            return httpx.Response(200, json={"recordings": []})
        return httpx.Response(200, json=COMPILATION_NOISE)

    http = httpx.Client(transport=httpx.MockTransport(handler))
    client = MusicBrainzClient(http, sleep=lambda s: None, clock=lambda: 0.0)
    info = client.lookup("Journey", "Don't Stop Believin'")
    assert info is not None
    assert info.first_year == 1981
    assert len(seen) == 2
    assert "firstreleasedate" not in seen[1].url.params["query"]
    assert seen[1].url.params["limit"] == "100"
