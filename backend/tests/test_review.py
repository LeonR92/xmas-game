"""R15 review API (D20): passphrase, rate limit, list order and filters, PATCH effects."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from app.review.service_layer import RateLimiter
from tests.conftest import TableFactory
from tests.support import CHRISTMAS_TITLES, FIXTURE_SONGS, FakeClock, Table

PASS = "open sesame"
AUTH = {"X-Admin-Passphrase": PASS}
RANK = {"needs_check": 0, "unreviewed": 1, "broken": 2, "good": 3}


def review_table(make_table: TableFactory, **kwargs: Any) -> Table:
    return make_table(admin_passphrase=PASS, **kwargs)


def items(table: Table, **params: Any) -> dict[str, Any]:
    response = table.client.get("/api/review/songs", params=params, headers=AUTH)
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def song_id(table: Table, title: str) -> int:
    for item in items(table, limit=100)["items"]:
        if item["title"] == title:
            return int(item["id"])
    raise AssertionError(title)


def patch(table: Table, title: str, body: dict[str, Any]) -> Any:
    return table.client.patch(f"/api/review/songs/{song_id(table, title)}", json=body, headers=AUTH)


# ---- disabled -----------------------------------------------------------------------------


def test_review_api_is_off_without_a_passphrase_setting(make_table: TableFactory) -> None:
    table = make_table()
    for headers in ({}, AUTH):
        assert table.client.get("/api/review/summary", headers=headers).status_code == 404
        assert table.client.get("/api/review/songs", headers=headers).status_code == 404
        assert (
            table.client.patch(
                "/api/review/songs/1", json={"start_seconds": 1}, headers=headers
            ).status_code
            == 404
        )


# ---- T47 -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "headers", [{}, {"X-Admin-Passphrase": "wrong"}, {"X-Admin-Passphrase": ""}]
)
def test_without_the_right_passphrase_every_route_is_refused_and_nothing_changes(
    make_table: TableFactory, headers: dict[str, str]
) -> None:
    table = review_table(make_table)
    target = song_id(table, "Zebra Dance Anthem")
    before = table.client.get("/api/songs/stats").json()
    assert table.client.get("/api/review/summary", headers=headers).status_code == 403
    assert table.client.get("/api/review/songs", headers=headers).status_code == 403
    response = table.client.patch(
        f"/api/review/songs/{target}",
        json={"review_status": "broken", "start_seconds": 9},
        headers=headers,
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "wrong_passphrase"
    assert table.client.get("/api/songs/stats").json() == before
    zebra = next(i for i in items(table, limit=100)["items"] if i["id"] == target)
    assert (zebra["review_status"], zebra["start_seconds"]) == ("unreviewed", 42)


def test_right_passphrase_is_allowed_and_summary_counts(make_table: TableFactory) -> None:
    table = review_table(make_table)
    patch(table, "Zebra Dance Anthem", {"review_status": "good"})
    summary = table.client.get("/api/review/summary", headers=AUTH)
    assert summary.status_code == 200
    body = summary.json()
    assert body["total"] == len(FIXTURE_SONGS)
    assert body["by_status"] == {
        "unreviewed": len(FIXTURE_SONGS) - 1,
        "good": 1,
        "broken": 0,
        "needs_check": 0,
    }


# ---- limiter ------------------------------------------------------------------------------


def test_five_wrong_tries_in_a_minute_block_the_ip_until_the_minute_is_over(
    make_table: TableFactory,
) -> None:
    clock = FakeClock()
    table = review_table(make_table, clock=clock)
    bad = {"X-Admin-Passphrase": "nope"}
    for _ in range(5):
        assert table.client.get("/api/review/summary", headers=bad).status_code == 403
        clock.advance(1)
    blocked = table.client.get("/api/review/summary", headers=AUTH)
    assert blocked.status_code == 429  # even the right passphrase waits
    assert blocked.json()["error"]["code"] == "too_many_attempts"
    clock.advance(30)
    assert table.client.get("/api/review/summary", headers=AUTH).status_code == 429
    clock.advance(31)
    assert table.client.get("/api/review/summary", headers=AUTH).status_code == 200


def test_right_passphrase_does_not_count_as_a_try(make_table: TableFactory) -> None:
    table = review_table(make_table)
    for _ in range(10):
        assert table.client.get("/api/review/summary", headers=AUTH).status_code == 200


def test_limiter_counts_each_ip_on_its_own() -> None:
    clock = FakeClock()
    limiter = RateLimiter(clock, max_failures=5, window_seconds=60)
    for _ in range(5):
        limiter.record_failure("1.1.1.1")
    assert limiter.is_blocked("1.1.1.1") is True
    assert limiter.is_blocked("2.2.2.2") is False
    clock.advance(61)
    assert limiter.is_blocked("1.1.1.1") is False


# ---- T48 list -----------------------------------------------------------------------------


def test_list_is_ordered_needs_check_unreviewed_broken_good_then_year_and_artist(
    make_table: TableFactory,
) -> None:
    table = review_table(make_table)
    marks = {
        "Zebra Dance Anthem": "good",
        "Quokka Night Fever": "broken",
        "Walrus Moonlight": "needs_check",
        "Santa Lemur Bells": "needs_check",
        "Narwhal Skyline": "good",
    }
    for title, status in marks.items():
        patch(table, title, {"review_status": status})
    body = items(table)
    expected = sorted(
        FIXTURE_SONGS,
        key=lambda s: (RANK[marks.get(s["title"], "unreviewed")], s["year"], s["artist"]),
    )
    assert [i["title"] for i in body["items"]] == [s["title"] for s in expected]
    assert body["total"] == len(FIXTURE_SONGS)
    assert body["items"][0]["review_status"] == "needs_check"


def test_item_has_the_contract_fields(make_table: TableFactory) -> None:
    table = review_table(make_table)
    item = items(table)["items"][0]
    assert set(item) == {
        "id",
        "artist",
        "title",
        "year",
        "tags",
        "difficulty",
        "video_id",
        "start_seconds",
        "fallback_url",
        "review_status",
        "pipeline",
    }
    assert item["pipeline"] is None


def test_filter_by_status(make_table: TableFactory) -> None:
    table = review_table(make_table)
    patch(table, "Zebra Dance Anthem", {"review_status": "good"})
    body = items(table, status="good")
    assert [i["title"] for i in body["items"]] == ["Zebra Dance Anthem"]
    assert body["total"] == 1
    assert items(table, status="")["total"] == len(FIXTURE_SONGS)  # empty means no filter
    response = table.client.get("/api/review/songs", params={"status": "bogus"}, headers=AUTH)
    assert response.status_code == 422


@pytest.mark.parametrize(
    ("q", "titles"),
    [
        ("zEbRa", ["Zebra Dance Anthem"]),
        ("ALPHA", ["Zebra Dance Anthem"]),
        ("moonlight", ["Walrus Moonlight"]),
        ("%", []),  # a wildcard is plain text
        ("_", []),
        ("nothing like this", []),
    ],
)
def test_search_is_case_insensitive_over_artist_and_title(
    make_table: TableFactory, q: str, titles: list[str]
) -> None:
    table = review_table(make_table)
    body = items(table, q=q)
    assert sorted(i["title"] for i in body["items"]) == titles
    assert body["total"] == len(titles)


def test_search_and_status_combine(make_table: TableFactory) -> None:
    table = review_table(make_table)
    patch(table, "Zebra Dance Anthem", {"review_status": "good"})
    assert items(table, q="alpha", status="broken")["total"] == 0
    assert items(table, q="alpha", status="good")["total"] == 1


def test_pagination_pages_are_consistent_and_bounded(make_table: TableFactory) -> None:
    table = review_table(make_table)
    everything = [i["id"] for i in items(table)["items"]]
    first = items(table, limit=3, offset=0)
    second = items(table, limit=3, offset=3)
    assert first["total"] == second["total"] == len(FIXTURE_SONGS)
    assert [i["id"] for i in first["items"] + second["items"]] == everything[:6]
    assert items(table, limit=3, offset=100)["items"] == []
    assert len(items(table, limit=100)["items"]) == len(FIXTURE_SONGS)
    for params in ({"limit": 0}, {"limit": 101}, {"offset": -1}, {"limit": "x"}):
        response = table.client.get("/api/review/songs", params=params, headers=AUTH)
        assert response.status_code == 422, params


def test_pipeline_reasons_are_merged_for_the_page(make_table: TableFactory, tmp_path: Path) -> None:
    state = tmp_path / "state.json"
    entry = {
        "needs_check": True,
        "flags": ["year_mismatch"],
        "year_status": "mismatch",
        "mb_year": 1982,
        "year_diff": 1,
        "confidence": "low",
        "embed_status": "ok",
        "play_status": "error",
        "mb_length_seconds": 200,
    }
    state.write_text(json.dumps({"Alpha Band|Zebra Dance Anthem": entry}), encoding="utf-8")
    table = review_table(make_table, state_path=state)
    body = items(table, limit=100)
    zebra = next(i for i in body["items"] if i["title"] == "Zebra Dance Anthem")
    assert zebra["review_status"] == "needs_check"
    assert zebra["pipeline"] == {
        "flags": ["year_mismatch"],
        "year_status": "mismatch",
        "mb_year": 1982,
        "year_diff": 1,
        "confidence": "low",
        "embed_status": "ok",
        "play_status": "error",
    }
    assert body["items"][0]["title"] == "Zebra Dance Anthem"
    others = [i for i in body["items"] if i["title"] != "Zebra Dance Anthem"]
    assert all(i["pipeline"] is None for i in others)


# ---- T48 PATCH ----------------------------------------------------------------------------


def test_patch_changes_status_and_start_seconds_and_returns_the_item(
    make_table: TableFactory,
) -> None:
    table = review_table(make_table)
    response = patch(table, "Zebra Dance Anthem", {"review_status": "good", "start_seconds": 61})
    assert response.status_code == 200
    item = response.json()
    assert (item["title"], item["review_status"], item["start_seconds"]) == (
        "Zebra Dance Anthem",
        "good",
        61,
    )
    again = next(i for i in items(table, status="good")["items"])
    assert again["start_seconds"] == 61


def test_patch_accepts_one_field_and_keeps_the_other(make_table: TableFactory) -> None:
    table = review_table(make_table)
    patch(table, "Zebra Dance Anthem", {"start_seconds": 10})
    item = patch(table, "Zebra Dance Anthem", {"review_status": "broken"}).json()
    assert (item["review_status"], item["start_seconds"]) == ("broken", 10)


@pytest.mark.parametrize(
    "body",
    [
        {"review_status": "bogus"},
        {"review_status": 3},
        {"start_seconds": -1},
        {"start_seconds": 1.5},
        {"start_seconds": "12"},
        {"start_seconds": True},
        {},
    ],
)
def test_patch_rejects_invalid_values_and_changes_nothing(
    make_table: TableFactory, body: dict[str, Any]
) -> None:
    table = review_table(make_table)
    before = items(table, limit=100)
    assert patch(table, "Zebra Dance Anthem", body).status_code == 422
    assert items(table, limit=100) == before


def test_patch_unknown_song_is_404(make_table: TableFactory) -> None:
    table = review_table(make_table)
    response = table.client.patch(
        "/api/review/songs/99999", json={"start_seconds": 1}, headers=AUTH
    )
    assert response.status_code == 404


def test_review_marks_change_which_songs_the_game_chooses(make_table: TableFactory) -> None:
    table = review_table(make_table)
    for song in FIXTURE_SONGS:
        if song["title"] not in CHRISTMAS_TITLES and song["title"] != "Zebra Dance Anthem":
            patch(table, song["title"], {"review_status": "broken"})
    patch(table, "Zebra Dance Anthem", {"review_status": "good", "start_seconds": 99})
    table.start()
    for _ in range(3):  # only the good song is eligible; the used list resets each time
        song = table.views[table.dj]["song"]
        assert song["title"] == "Zebra Dance Anthem"
        assert song["start_seconds"] == 99
        table.play_turn("none")
    patch(table, "Zebra Dance Anthem", {"review_status": "needs_check"})
    table.play_turn("none")
    assert table.views[table.dj]["notice"] == "no_songs"
