"""A3 turns, judging and movement through the real WebSocket routes (T69 to T80, T11, T12)."""

from __future__ import annotations

from typing import Any

import pytest

from app.game import rules
from app.songs import service_layer as songs_service
from tests.conftest import TableFactory
from tests.support import (
    CHRISTMAS_TITLES,
    FIXTURE_SONGS,
    NORMAL_TITLES,
    Table,
    assert_no_song_data,
)

BOARD = rules.build_board()
REMOVED_VIEW_KEYS = {
    "last_roll",
    "category",
    "stage",
    "bet",
    "blizzard_options",
    "cassettes_enabled",
}


# ---- R3 turns and roles -----------------------------------------------------------------


def test_first_guesser_comes_from_the_seed(make_table: TableFactory) -> None:
    guessers = []
    for seed in range(8):
        table = make_table(seed=seed).start()
        guesser = table.guesser
        assert table.views[guesser]["you"]["role"] == "guesser"
        assert table.views[1 - guesser]["you"]["role"] == "dj"
        assert table.views[0]["guesser"] == guesser
        assert table.views[0]["dj"] == 1 - guesser
        guessers.append(guesser)
    assert set(guessers) == {0, 1}
    again = make_table(seed=3).start()
    first = make_table(seed=3).start()
    assert again.guesser == first.guesser


def test_roles_alternate_every_turn(table: Table) -> None:
    """T11"""
    seen = []
    for _ in range(3):
        seen.append(table.guesser)
        table.play_turn("none")
        assert table.views[0]["turn"] == table.game.turn.number
    assert seen[1] == 1 - seen[0]
    assert seen[2] == seen[0]


def test_wrong_role_actions_are_refused(table: Table) -> None:
    """T12"""
    guesser, dj = table.guesser, table.dj
    table.assert_refused(guesser, "judge", "wrong_role", result="both")
    table.assert_refused(guesser, "next_song", "wrong_role")
    table.assert_refused(dj, "rematch", "wrong_phase")


def test_actions_need_the_current_turn_and_phase(table: Table) -> None:
    dj = table.dj
    table.assert_refused(dj, "judge", "stale_turn", turn=99, result="both")
    table.assert_refused(dj, "continue", "wrong_phase")  # nothing to continue before the judge
    table.judge("none")
    table.assert_refused(dj, "judge", "wrong_phase", result="both")  # repeated judge has no effect
    table.finish_turn()
    table.assert_refused(dj, "continue", "stale_turn", turn=1)  # repeated continue


def test_malformed_messages_are_refused(table: Table) -> None:
    table.sockets[0].send_json({"type": "teleport"})
    reply = table.sockets[0].receive_json()
    assert reply["type"] == "error"
    assert reply["code"] == "invalid_message"
    table.assert_quiet(1)


# ---- T69 the turn goes straight to the clip ---------------------------------------------


@pytest.mark.parametrize(
    ("position", "square"),
    [(0, "start"), (1, "song"), (4, "gift_box"), (7, "christmas_bonus")],
)
def test_a_turn_starts_with_the_clip_on_every_kind_of_square(
    table: Table, position: int, square: str
) -> None:
    """T69: no die, no roll, no category pick, no bet."""
    guesser, dj = table.guesser, table.dj
    reply = table.turn_at(position)
    assert reply["phase"] == "clip"
    assert reply["square_category"] == square
    assert table.views[dj]["allowed_actions"] == ["judge", "next_song"]
    assert table.views[guesser]["allowed_actions"] == ["give_up"]
    for view in table.views.values():
        assert not REMOVED_VIEW_KEYS & set(view)
        assert all("cassettes" not in player for player in view["players"])


def test_a_new_game_starts_on_the_clip_of_turn_one(table: Table) -> None:
    """T69"""
    for seat in (0, 1):
        assert table.views[seat]["phase"] == "clip"
        assert table.views[seat]["turn"] == 1
        assert [p["position"] for p in table.views[seat]["players"]] == [0, 0]
    assert table.views[table.dj]["song"]["title"] in NORMAL_TITLES


# ---- T73, T78 judge options and refused results -----------------------------------------


def test_the_dj_gets_three_options_and_the_guesser_none(table: Table) -> None:
    """T73 (backend part)"""
    assert table.views[table.dj]["judge_options"] == ["both", "one", "none"]
    assert table.views[table.guesser]["judge_options"] == []


@pytest.mark.parametrize("result", ["correct", "wrong", "exact", "within_one", "bogus", ""])
def test_old_and_unknown_results_are_refused(table: Table, result: str) -> None:
    """T78"""
    table.assert_refused(table.dj, "judge", "invalid_result", result=result)


def test_the_guesser_cannot_judge_and_the_turn_must_match(table: Table) -> None:
    """T78"""
    table.assert_refused(table.guesser, "judge", "wrong_role", result="both")
    table.assert_refused(table.dj, "judge", "stale_turn", turn=2, result="both")


# ---- T77 old message types ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("type", "fields"),
    [
        ("roll", {}),
        ("choose_category", {"category": "title"}),
        ("bet", {"amount": 1}),
        ("next_stage", {}),
        ("play", {}),
    ],
)
def test_old_message_types_are_refused_with_the_error_event(
    table: Table, type: str, fields: dict[str, object]
) -> None:
    """T77: the connection stays open, the state and the broadcast do not change."""
    for seat in (table.guesser, table.dj):
        table.assert_refused(seat, type, "invalid_message", **fields)


# ---- T74, T75 judging and movement -------------------------------------------------------


@pytest.mark.parametrize(
    ("result", "end"),
    [("both", 8), ("one", 7), ("none", 6)],
)
def test_judge_on_square_5_moves_three_two_one_and_swaps_roles(
    table: Table, result: str, end: int
) -> None:
    """T74"""
    guesser, dj = table.guesser, table.dj
    table.turn_at(5)
    reply = table.judge(result)
    assert reply["type"] == "state"
    assert reply["phase"] == "reveal"
    assert reply["result"]["result"] == result
    assert reply["result"]["steps"] == end - 5
    assert reply["result"]["start"] == 5
    assert reply["result"]["end"] == end
    assert table.position(guesser) == end
    assert [p["position"] for p in reply["players"]][guesser] == end
    reply = table.finish_turn()
    assert reply["turn"] == 2
    assert reply["guesser"] == dj
    assert reply["phase"] == "clip"


@pytest.mark.parametrize(
    ("result", "end"),
    [("both", 11), ("one", 10), ("none", 8)],
)
def test_judge_on_a_christmas_square_adds_one_for_both_and_one(
    table: Table, result: str, end: int
) -> None:
    """T75: +4, +3, +1 from square 7."""
    table.turn_at(7)
    table.judge(result)
    assert table.position(table.guesser) == end


def test_the_christmas_extra_uses_the_square_where_the_turn_starts(table: Table) -> None:
    """G5: starting on a Song square next to a Christmas square gives no extra."""
    table.turn_at(6)
    table.judge("both")
    assert table.position(table.guesser) == 9


# ---- T76 the end of the game -------------------------------------------------------------


@pytest.mark.parametrize(
    ("position", "result"),
    [(29, "none"), (29, "both"), (28, "one"), (28, "both"), (27, "both"), (27, "one")],
)
def test_a_move_to_or_past_30_stops_on_30_and_wins(
    table: Table, position: int, result: str
) -> None:
    """T76"""
    guesser, dj = table.guesser, table.dj
    table.turn_at(position)
    reply = table.judge(result)
    assert reply["phase"] == "game_over"
    assert reply["winner"] == guesser
    assert table.position(guesser) == 30
    for seat in (guesser, dj):
        assert table.views[seat]["allowed_actions"] == ["rematch", "like"]
        assert table.views[seat]["song"]["title"]
    table.assert_refused(dj, "judge", "wrong_phase", result="both")
    table.assert_refused(dj, "continue", "wrong_phase")


def test_a_move_that_stays_below_30_does_not_end_the_game(table: Table) -> None:
    table.turn_at(26)
    reply = table.judge("both")
    assert reply["phase"] == "reveal"
    assert table.position(table.guesser) == 29


def test_board_route_is_the_same_for_every_game(make_table: TableFactory) -> None:
    first = make_table().client.get("/api/board").json()
    second = make_table().client.get("/api/board").json()
    assert first == second
    assert first["squares"] == list(BOARD)


# ---- T70, T71, T72 song choice -----------------------------------------------------------


@pytest.mark.parametrize("position", [0, 1, 10])
def test_song_squares_and_start_pick_a_normal_song(table: Table, position: int) -> None:
    """T70"""
    table.turn_at(position)
    assert table.views[table.dj]["song"]["title"] in NORMAL_TITLES


def test_a_christmas_square_picks_a_christmas_song(make_table: TableFactory) -> None:
    """T71"""
    for _ in range(4):
        table = make_table().start()
        table.turn_at(7)
        assert table.views[table.dj]["song"]["title"] in CHRISTMAS_TITLES


def test_a_christmas_square_without_christmas_songs_uses_any_eligible_song(table: Table) -> None:
    """T72: the existing fallback. No crash, R12 holds."""
    for title in CHRISTMAS_TITLES:
        table.set_status(title, "broken")
    table.turn_at(7)
    assert table.views[table.dj]["song"]["title"] in NORMAL_TITLES
    assert table.views[table.dj]["notice"] is None


def test_long_games_on_christmas_squares_never_pick_a_broken_song(table: Table) -> None:
    """T72: the used songs reset when none is left. The broken song never appears."""
    table.set_status("Zebra Dance Anthem", "broken")
    for _ in range(12):
        table.turn_at(7)
        title = table.views[table.dj]["song"]["title"]
        assert title != "Zebra Dance Anthem"
        table.judge("none")
        table.finish_turn()


def test_only_unused_good_or_unreviewed_songs_are_chosen(make_table: TableFactory) -> None:
    """T70, R12"""
    table = make_table()
    table.set_status("Ocelot Carnival", "broken")
    table.set_status("Narwhal Skyline", "needs_check")
    table.set_status("Walrus Moonlight", "good")
    table.start()
    eligible = {
        "Zebra Dance Anthem",
        "Quokka Night Fever",
        "Walrus Moonlight",
        "Pangolin Heartbeat",
    }
    first_round = song_titles_for_turns(table, 4)
    assert set(first_round) == eligible  # no repeat while unused songs are left
    second_round = song_titles_for_turns(table, 4)  # pool exhausted: the used list resets
    assert set(second_round) == eligible


def song_titles_for_turns(table: Table, turns: int) -> list[str]:
    titles = []
    for _ in range(turns):
        titles.append(table.views[table.dj]["song"]["title"])
        table.game.players[table.guesser].position = 12  # a plain square, no card opens
        table.judge("none")
        table.finish_turn()
    return titles


def test_next_song_marks_needs_check_and_draws_another_song(table: Table) -> None:
    guesser, dj = table.guesser, table.dj
    failed = table.views[dj]["song"]["title"]
    reply = table.send(dj, "next_song")
    assert reply["phase"] == "clip"
    assert reply["turn"] == 1
    assert table.views[dj]["song"]["title"] != failed
    assert_no_song_data(table.views[guesser])
    table.set_status(failed, "needs_check")  # idempotent; the server already did it
    stats = table.client.get("/api/songs/stats").json()
    assert stats["by_status"]["needs_check"] == 1


def test_no_song_left_ends_the_turn_without_a_move(table: Table) -> None:
    """G18: a turn with no song shows a notice and a Continue button, and moves nobody."""
    for song in FIXTURE_SONGS:
        table.set_status(song["title"], "broken")
    guesser = table.guesser
    table.judge("none")
    reply = table.finish_turn()
    assert reply["notice"] == "no_songs"
    assert reply["phase"] == "reveal"
    assert reply["song"] is None
    assert reply["result"] is None
    assert reply["allowed_actions"] == ["continue"]
    assert reply["turn"] == 2
    assert reply["guesser"] == 1 - guesser
    reply = table.finish_turn()  # Continue on a turn without a song just passes the turn
    assert reply["turn"] == 3
    assert reply["notice"] == "no_songs"
    assert table.position(guesser) == 1


# ---- R5 hidden song data (T80) -----------------------------------------------------------


def test_guesser_never_gets_song_data_before_the_reveal(table: Table) -> None:
    """T80, G19"""
    guesser, dj = table.guesser, table.dj
    table.turn_at(2)
    assert_no_song_data(table.views[guesser])
    # reconnect payload
    table.disconnect(guesser)
    assert_no_song_data(table.connect(guesser))
    # HTTP payload
    response = table.client.get(
        f"/api/rooms/{table.code}/state", headers={"X-Seat-Token": table.tokens[guesser]}
    )
    assert_no_song_data(response.json())
    # the DJ payload has everything
    song = table.views[dj]["song"]
    assert {"title", "artist", "year", "video_id", "fallback_url"} <= set(song)
    assert song["title"] in NORMAL_TITLES
    source = next(s for s in FIXTURE_SONGS if s["title"] == song["title"])
    assert song["start_seconds"] == source["start_seconds"]
    assert song["clip_start_seconds"] == source["start_seconds"]
    assert song["clip_duration_seconds"] == 30


def test_reveal_shows_title_artist_year_on_both_devices(table: Table) -> None:
    """T80"""
    guesser, dj = table.guesser, table.dj
    table.turn_at(2)
    title = table.views[dj]["song"]["title"]
    table.judge("both")
    expected = next(s for s in FIXTURE_SONGS if s["title"] == title)
    for seat in (guesser, dj):
        view = table.views[seat]
        assert view["phase"] == "reveal"
        assert view["song"]["title"] == title
        assert view["song"]["artist"] == expected["artist"]
        assert view["song"]["year"] == expected["year"]
    assert "video_id" not in table.views[guesser]["song"]
    assert "fallback_url" not in table.views[guesser]["song"]


# ---- T81 no cassettes --------------------------------------------------------------------


def test_the_game_has_no_cassettes_anywhere(table: Table) -> None:
    """T81"""
    table.judge("one")
    for view in table.views.values():
        assert "cassettes_enabled" not in view
        assert all("cassettes" not in player for player in view["players"])
        assert "cassette_lost" not in view["result"]
    game = table.game
    assert all(not hasattr(player, "cassettes") for player in game.players)
    assert not hasattr(game, "cassettes_enabled")


# ---- R12 rematch -------------------------------------------------------------------------


def win_the_game(table: Table) -> None:
    table.turn_at(28)
    table.judge("both")


def test_rematch_starts_a_new_game_after_both_agree(table: Table) -> None:
    """T76, T89: a rematch starts fresh."""
    win_the_game(table)
    used_before = set(table.game.used_song_ids)
    assert used_before
    table.game.deck = []
    table.game.players[0].double_dip = True
    table.game.pending_skips = 1
    reply = table.send(0, "rematch")
    assert reply["phase"] == "game_over"
    assert reply["rematch"] == [0]
    table.send(0, "rematch")  # repeated vote has no effect
    assert table.views[1]["rematch"] == [0]
    reply = table.send(1, "rematch")
    assert reply["phase"] == "clip"
    assert reply["winner"] is None
    assert reply["rematch"] == []
    assert [p["position"] for p in reply["players"]] == [0, 0]
    assert [p["double_dip"] for p in reply["players"]] == [False, False]
    assert sorted(table.game.deck) == ["double_dip", "encore", "sleigh_boost"]
    assert table.game.pending_skips == 0
    assert table.game.used_song_ids >= used_before
    assert reply["turn"] == 1


def test_rematch_is_refused_during_a_game(table: Table) -> None:
    table.assert_refused(0, "rematch", "wrong_phase")


def test_a_new_turn_is_visible_only_together_with_its_song(
    table: Table, monkeypatch: pytest.MonkeyPatch
) -> None:
    """QA finding: a reconnect during the song draw must not see a clip turn without a song."""
    seen: list[tuple[str, bool]] = []
    pick = songs_service.pick_song

    async def watching_pick(*args: Any, **kwargs: Any) -> Any:
        turn = table.game.turn
        seen.append((turn.phase.value, turn.song is not None))
        return await pick(*args, **kwargs)

    monkeypatch.setattr(songs_service, "pick_song", watching_pick)
    table.judge("none")
    reply = table.finish_turn()
    assert reply["phase"] == "clip"
    assert seen, "the next turn drew a song"
    assert ("clip", False) not in seen
