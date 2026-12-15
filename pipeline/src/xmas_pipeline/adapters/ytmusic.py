"""ytmusicapi search (unauthenticated)."""

from typing import Any, Literal, Protocol

from ytmusicapi.exceptions import YTMusicError

from xmas_pipeline.models import SearchCandidate, ServiceUnavailableError

RESULT_LIMIT = 10


class YtMusicLike(Protocol):
    def search(
        self, query: str, *, filter: Literal["songs", "videos"] | None = None, limit: int = 20
    ) -> list[dict[str, Any]]: ...


def to_candidates(results: list[dict[str, Any]], is_topic: bool) -> list[SearchCandidate]:
    candidates = []
    for result in results:
        video_id = result.get("videoId")
        if not video_id:
            continue
        candidates.append(
            SearchCandidate(
                video_id=str(video_id),
                title=str(result.get("title", "")),
                artists=tuple(str(a.get("name", "")) for a in result.get("artists") or []),
                duration_seconds=result.get("duration_seconds"),
                is_topic=is_topic,
            )
        )
    return candidates


class YtMusicSearcher:
    """Songs results are the auto-generated Topic audio tracks. Videos come after them."""

    def __init__(self, client: YtMusicLike) -> None:
        self.client = client

    def search(self, artist: str, title: str) -> list[SearchCandidate]:
        query = f"{artist} {title}"
        try:
            songs = self.client.search(query, filter="songs", limit=RESULT_LIMIT)
            videos = self.client.search(query, filter="videos", limit=RESULT_LIMIT)
        except (YTMusicError, OSError) as error:
            raise ServiceUnavailableError(
                f"YouTube Music search failed ({type(error).__name__})"
            ) from error
        return to_candidates(songs, is_topic=True) + to_candidates(videos, is_topic=False)
