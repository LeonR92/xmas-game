"""YouTube Data API v3 videos.list client."""

from typing import Any

import httpx

from xmas_pipeline.decisions import parse_iso_duration
from xmas_pipeline.models import ServiceUnavailableError, VideoInfo

VIDEOS_URL = "https://www.googleapis.com/youtube/v3/videos"


def region_set(restriction: dict[str, Any], key: str) -> frozenset[str] | None:
    values = restriction.get(key)
    return frozenset(values) if isinstance(values, list) else None


def parse_video(item: dict[str, Any]) -> VideoInfo:
    details = item.get("contentDetails", {})
    restriction = details.get("regionRestriction", {})
    return VideoInfo(
        embeddable=bool(item.get("status", {}).get("embeddable", False)),
        blocked_regions=region_set(restriction, "blocked"),
        allowed_regions=region_set(restriction, "allowed"),
        duration_seconds=parse_iso_duration(str(details.get("duration", ""))),
    )


class YouTubeDataClient:
    def __init__(self, http: httpx.Client, api_key: str) -> None:
        self.http = http
        self.api_key = api_key

    def fetch(self, video_ids: list[str]) -> dict[str, VideoInfo]:
        params = {"part": "status,contentDetails", "id": ",".join(video_ids), "key": self.api_key}
        try:
            response = self.http.get(VIDEOS_URL, params=params)
        except httpx.HTTPError as error:
            # The error text can contain the URL with the key, so only the type is kept.
            raise ServiceUnavailableError(f"network error {type(error).__name__}") from error
        if response.status_code != httpx.codes.OK:
            raise ServiceUnavailableError(f"YouTube Data API answered HTTP {response.status_code}")
        return {item["id"]: parse_video(item) for item in response.json().get("items", [])}
