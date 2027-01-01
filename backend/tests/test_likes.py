"""R3 and R4: liking the revealed song and the liked list at the end."""

from __future__ import annotations

import json
from typing import Any

from tests.support import FIXTURE_SONGS, NORMAL_TITLES, Table


def like(table: Table, seat: int, liked: bool = True) -> dict[str, Any]:
    """A like answers only the player who sent it. The other phone hears nothing."""
    table.sockets[seat].send_json({"type": "like", "turn": table.game.turn.number, "liked": liked})
    reply: dict[str, Any] = table.sockets[seat].receive_json()
    assert reply["type"] == "state", reply
    table.views[seat] = reply
    table.assert_quiet(1 - seat)
    return reply


def titles(view: dict[str, Any]) -> list[str]:
    return [song["title"] for song in view["liked_songs"]]


def reveal(table: Table, position: int = 12) -> str:
    """Judge the current turn from a plain square. Return the title of its song."""
    table.turn_at(position)
    title = str(table.views[table.dj]["song"]["title"])
    table.judge("none")
    return title


def win(table: Table) -> str:
    return reveal(table, 29)


def test_a_player_likes_and_unlikes_the_revealed_song(table: Table) -> None:
    reveal(table)
    for seat in (0, 1):
        assert table.views[seat]["allowed_actions"] == ["continue", "like"]
        assert table.views[seat]["liked"] is False
    assert like(table, 0)["liked"] is True
    assert like(table, 0)["liked"] is True  # a repeat changes nothing
    assert like(table, 0, False)["liked"] is False
    assert like(table, 0, False)["liked"] is False


def test_the_other_player_learns_nothing_about_a_like(table: Table) -> None:
    reveal(table)
    before = dict(table.views[1])
    like(table, 0)
    response = table.client.get(
        f"/api/rooms/{table.code}/state", headers={"X-Seat-Token": table.tokens[1]}
    )
    assert response.json()["liked"] is False
    assert response.json()["liked_songs"] == before["liked_songs"] == []
    assert len(table.views[0]["liked_songs"]) == 1


def test_the_heart_is_still_set_after_a_reconnect(table: Table) -> None:
    reveal(table)
    like(table, 0)
    table.disconnect(0)
    assert table.connect(0)["liked"] is True


def test_like_is_refused_without_a_revealed_song(table: Table) -> None:
    for seat in (0, 1):
        assert "like" not in table.views[seat]["allowed_actions"]
        table.assert_refused(seat, "like", "wrong_phase", liked=True)
    table.turn_at(3)
    table.judge("none")
    table.assert_refused(0, "like", "stale_turn", turn=99, liked=True)
    table.assert_refused(0, "like", "invalid_message")
    assert table.finish_turn()["phase"] == "gift"
    table.assert_refused(0, "like", "wrong_phase", liked=True)


def test_a_turn_without_a_song_has_no_like(table: Table) -> None:
    for song in FIXTURE_SONGS:
        table.set_status(song["title"], "broken")
    table.judge("none")
    reply = table.finish_turn()
    assert reply["notice"] == "no_songs"
    assert reply["allowed_actions"] == ["continue"]
    table.assert_refused(0, "like", "wrong_phase", liked=True)


def test_each_player_gets_only_their_own_list_at_any_time(table: Table) -> None:
    first = reveal(table)
    like(table, 0)
    assert titles(table.views[0]) == [first]
    assert table.finish_turn()["phase"] == "clip"
    assert titles(table.views[0]) == [first]  # also while the next song plays
    assert table.views[1]["liked_songs"] == []
    second = reveal(table)
    like(table, 0)
    like(table, 1)
    assert titles(table.views[0]) == [first, second]
    table.finish_turn()
    last = win(table)
    assert titles(table.views[0]) == [first, second]
    assert titles(table.views[1]) == [second]
    source = next(song for song in FIXTURE_SONGS if song["title"] == first)
    assert table.views[0]["liked_songs"][0] == {
        "title": first,
        "artist": source["artist"],
        "year": source["year"],
        "url": source["fallback_url"],
    }
    assert first not in json.dumps(table.views[1])
    for seat in (0, 1):
        assert table.views[seat]["allowed_actions"] == ["rematch", "like"]
    assert titles(like(table, 0)) == [first, second, last]  # updates at once
    assert titles(like(table, 0, False)) == [first, second]


def test_a_player_without_likes_gets_an_empty_list(table: Table) -> None:
    win(table)
    assert table.views[0]["liked_songs"] == []


def test_a_song_played_twice_is_listed_once(table: Table) -> None:
    for title in NORMAL_TITLES - {"Zebra Dance Anthem"}:
        table.set_status(title, "broken")
    table.turn_at(12)
    for _ in range(2):
        assert reveal(table) == "Zebra Dance Anthem"
        like(table, 0)
        table.finish_turn()
    win(table)
    assert titles(table.views[0]) == ["Zebra Dance Anthem"]


def test_a_liked_song_that_plays_again_is_not_marked_during_the_clip(table: Table) -> None:
    for title in NORMAL_TITLES - {"Zebra Dance Anthem"}:
        table.set_status(title, "broken")
    title = reveal(table)
    next_guesser = table.dj
    like(table, next_guesser)
    assert table.finish_turn()["phase"] == "clip"
    assert table.guesser == next_guesser
    assert table.views[table.dj]["song"]["title"] == title
    assert table.views[next_guesser]["liked"] is False


def test_likes_stay_over_a_rematch(table: Table) -> None:
    first = win(table)
    like(table, 0)
    table.send(0, "rematch")
    assert table.views[0]["allowed_actions"] == ["like"]
    table.send(1, "rematch")
    assert titles(table.views[0]) == [first]
    assert table.views[1]["liked_songs"] == []
    second = win(table)
    like(table, 0)
    assert titles(table.views[0]) == [first, second]
    assert table.views[1]["liked_songs"] == []
