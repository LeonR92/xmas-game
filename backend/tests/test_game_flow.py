"""R3, R4, R5, R7 to R12 through the real WebSocket routes."""

from __future__ import annotations

import pytest

from app.game import rules
from tests.conftest import TableFactory
from tests.support import (
    CHRISTMAS_TITLES,
    FIXTURE_SONGS,
    NORMAL_TITLES,
    Table,
    assert_no_song_data,
)

BOARD = rules.build_board()


# ---- R3 turns and roles ---------------------------------------------------------------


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
    seen = []
    for _ in range(3):
        seen.append(table.guesser)
        table.play_turn("artist", "wrong")
        assert table.views[0]["turn"] == table.game.turn.number
    assert seen[1] == 1 - seen[0]
    assert seen[2] == seen[0]


def test_wrong_role_actions_are_refused(table: Table) -> None:
    guesser, dj = table.guesser, table.dj
    table.assert_refused(dj, "roll", "wrong_role")
    table.roll_to("artist")
    table.assert_refused(dj, "bet", "wrong_role")
    table.assert_refused(guesser, "play", "wrong_role")
    table.assert_refused(guesser, "judge", "wrong_role", result="correct")
    table.send(guesser, "bet")
    table.send(dj, "play")
    table.assert_refused(guesser, "judge", "wrong_role", result="correct")
    table.assert_refused(guesser, "next_song", "wrong_role")


def test_actions_need_the_current_turn_and_phase(table: Table) -> None:
    guesser, dj = table.guesser, table.dj
    table.assert_refused(guesser, "roll", "stale_turn", turn=99)
    table.roll_to("artist")
    table.assert_refused(guesser, "roll", "wrong_phase")  # repeated roll has no effect
    table.assert_refused(dj, "judge", "wrong_phase", result="correct")  # clip not played yet
    table.send(dj, "play")
    table.send(dj, "judge", result="wrong")
    table.finish_turn()
    table.assert_refused(dj, "continue", "stale_turn", turn=1)  # repeated continue


def test_malformed_messages_are_refused(table: Table) -> None:
    table.sockets[0].send_json({"type": "teleport"})
    reply = table.sockets[0].receive_json()
    assert reply["type"] == "error"
    assert reply["code"] == "invalid_message"
    table.assert_quiet(1)


# ---- R4 board and die -----------------------------------------------------------------


@pytest.mark.parametrize("die", [1, 6])
def test_roll_moves_and_sets_the_category(table: Table, die: int) -> None:
    guesser = table.guesser
    table.rng.dice.append(die)
    reply = table.send(guesser, "roll")
    assert reply["last_roll"] == die
    assert table.position(guesser) == die
    assert reply["square_category"] == BOARD[die]
    assert table.views[1 - guesser]["last_roll"] == die
    assert [p["position"] for p in reply["players"]][guesser] == die


def test_board_route_is_the_same_for_every_game(make_table: TableFactory) -> None:
    first = make_table().client.get("/api/board").json()
    second = make_table().client.get("/api/board").json()
    assert first == second
    assert first["squares"] == list(BOARD)


def test_roll_that_passes_square_30_wins(table: Table) -> None:
    guesser = table.guesser
    table.game.players[guesser].position = 27
    table.rng.dice.append(6)
    reply = table.send(guesser, "roll")
    assert reply["phase"] == "game_over"
    assert reply["winner"] == guesser
    assert table.position(guesser) == 30


# ---- R5 hidden song data --------------------------------------------------------------


def test_guesser_never_gets_song_data_before_the_reveal(table: Table) -> None:
    guesser, dj = table.guesser, table.dj
    table.start_challenge("title")
    assert_no_song_data(table.views[guesser])
    table.send(guesser, "bet")
    assert_no_song_data(table.views[guesser])
    table.send(dj, "play")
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


def test_no_song_data_while_blizzard_pick_or_gift(table: Table) -> None:
    table.roll_to("blizzard")
    assert_no_song_data(table.views[table.guesser])
    assert table.views[table.dj]["song"] is None


def test_reveal_shows_title_artist_year_on_both_devices(table: Table) -> None:
    guesser, dj = table.guesser, table.dj
    table.start_challenge("artist")
    title = table.views[dj]["song"]["title"]
    table.play_and_judge("correct")
    expected = next(s for s in FIXTURE_SONGS if s["title"] == title)
    for seat in (guesser, dj):
        view = table.views[seat]
        assert view["phase"] == "reveal"
        assert view["song"]["title"] == title
        assert view["song"]["artist"] == expected["artist"]
        assert view["song"]["year"] == expected["year"]
    assert "video_id" not in table.views[guesser]["song"]
    assert "fallback_url" not in table.views[guesser]["song"]


# ---- R7 judging and movement ----------------------------------------------------------


@pytest.mark.parametrize(
    ("category", "result", "steps"),
    [
        ("artist", "correct", 2),
        ("artist", "wrong", 0),
        ("title", "correct", 2),
        ("title", "wrong", 0),
        ("year", "exact", 3),
        ("year", "within_one", 1),
        ("year", "wrong", 0),
    ],
)
def test_judge_table(table: Table, category: str, result: str, steps: int) -> None:
    guesser = table.guesser
    table.start_challenge(category)
    start = BOARD.index(category)
    reply = table.play_and_judge(result)
    assert reply["type"] == "state"
    assert table.position(guesser) == start + steps
    assert reply["result"]["result"] == result
    assert reply["result"]["steps"] == steps
    assert reply["phase"] == "reveal"


@pytest.mark.parametrize(
    ("category", "result"),
    [("artist", "exact"), ("title", "within_one"), ("year", "correct"), ("artist", "bogus")],
)
def test_options_of_another_category_are_refused(table: Table, category: str, result: str) -> None:
    table.start_challenge(category)
    table.send(table.dj, "play")
    table.assert_refused(table.dj, "judge", "invalid_result", result=result)


def test_view_lists_the_judge_options_for_the_dj_only(table: Table) -> None:
    table.start_challenge("year")
    table.send(table.dj, "play")
    assert table.views[table.dj]["judge_options"] == ["exact", "within_one", "wrong"]
    assert table.views[table.guesser]["judge_options"] == []


@pytest.mark.parametrize(
    ("position", "category", "result", "expected_position"),
    [(29, "year", "exact", 30), (29, "year", "within_one", 30), (28, "title", "correct", 30)],
)
def test_overshoot_stops_on_30_and_ends_the_game(
    table: Table, position: int, category: str, result: str, expected_position: int
) -> None:
    guesser = table.guesser
    assert BOARD[position] == category
    table.game.players[guesser].position = position - 1
    table.rng.dice.append(1)
    table.send(guesser, "roll")
    reply = table.play_and_judge(result)
    assert reply["phase"] == "game_over"
    assert reply["winner"] == guesser
    assert table.position(guesser) == expected_position


def test_move_to_29_does_not_end_the_game(table: Table) -> None:
    table.game.players[table.guesser].position = 26
    table.rng.dice.append(1)
    table.send(table.guesser, "roll")  # square 27: artist
    reply = table.play_and_judge("correct")
    assert reply["phase"] == "reveal"
    assert table.position(table.guesser) == 29


# ---- R8 intro sprint ------------------------------------------------------------------


def test_intro_sprint_stages_and_scores(make_table: TableFactory) -> None:
    for stage_wanted, steps in ((1, 3), (2, 2), (3, 1)):
        table = make_table().start()
        table.start_challenge("intro_sprint")
        dj = table.dj
        view = table.send(dj, "play")
        assert view["stage"] == 1
        song = table.views[dj]["song"]
        assert song["clip_start_seconds"] == 0
        assert song["clip_duration_seconds"] == 1
        for _ in range(stage_wanted - 1):
            table.send(dj, "next_stage")
        assert table.views[dj]["song"]["clip_duration_seconds"] == {1: 1, 2: 3, 3: 7}[stage_wanted]
        table.send(dj, "judge", result="correct")
        assert table.position(table.guesser) == BOARD.index("intro_sprint") + steps


def test_intro_sprint_wrong_only_after_stage_three(table: Table) -> None:
    table.start_challenge("intro_sprint")
    dj = table.dj
    table.send(dj, "play")
    table.assert_refused(dj, "judge", "invalid_result", result="wrong")
    table.send(dj, "next_stage")
    table.assert_refused(dj, "judge", "invalid_result", result="wrong")
    table.send(dj, "next_stage")
    assert table.views[dj]["judge_options"] == ["correct", "wrong"]
    table.assert_refused(dj, "next_stage", "no_more_stages")
    reply = table.send(dj, "judge", result="wrong")
    assert reply["result"]["steps"] == 0
    assert table.position(table.guesser) == BOARD.index("intro_sprint")


def test_next_stage_only_in_intro_sprint(table: Table) -> None:
    table.start_challenge("artist")
    table.send(table.dj, "play")
    table.assert_refused(table.dj, "next_stage", "wrong_phase")


# ---- R9 christmas bonus ---------------------------------------------------------------


def test_christmas_bonus_uses_christmas_songs_and_title_rules(make_table: TableFactory) -> None:
    for result, steps in (("correct", 3), ("wrong", 0)):
        table = make_table().start()
        table.start_challenge("christmas_bonus")
        assert table.views[table.dj]["song"]["title"] in CHRISTMAS_TITLES
        table.send(table.dj, "play")
        table.assert_refused(table.dj, "judge", "invalid_result", result="exact")
        table.send(table.dj, "judge", result=result)
        assert table.position(table.guesser) == BOARD.index("christmas_bonus") + steps


def test_christmas_songs_only_appear_in_the_christmas_bonus(table: Table) -> None:
    for category in ("artist", "title", "year", "intro_sprint", "artist", "title"):
        table.start_challenge(category)
        assert table.views[table.dj]["song"]["title"] in NORMAL_TITLES
        table.play_and_judge("wrong" if category != "intro_sprint" else "correct")
        table.finish_turn()


def test_christmas_bonus_falls_back_when_no_christmas_song_is_left(table: Table) -> None:
    for title in CHRISTMAS_TITLES:
        table.set_status(title, "broken")
    table.start_challenge("christmas_bonus")
    assert table.views[table.dj]["song"]["title"] in NORMAL_TITLES
    table.send(table.dj, "play")
    reply = table.send(table.dj, "judge", result="correct")
    assert reply["result"]["steps"] == 3


# ---- R10 cassettes --------------------------------------------------------------------


def test_each_player_starts_with_three_cassettes(table: Table) -> None:
    assert [p["cassettes"] for p in table.views[0]["players"]] == [3, 3]
    assert table.views[0]["cassettes_enabled"] is True


def test_bet_doubles_a_correct_move_and_keeps_the_cassette(table: Table) -> None:
    guesser = table.guesser
    table.start_challenge("title")
    reply = table.send(guesser, "bet")
    assert reply["bet"] is True
    reply = table.play_and_judge("correct")
    assert table.position(guesser) == BOARD.index("title") + 4
    assert reply["players"][guesser]["cassettes"] == 3


def test_bet_with_christmas_bonus_doubles_the_sum(table: Table) -> None:
    table.start_challenge("christmas_bonus")
    table.send(table.guesser, "bet")
    table.play_and_judge("correct")
    assert table.position(table.guesser) == BOARD.index("christmas_bonus") + 6


def test_lost_bet_removes_the_cassette(table: Table) -> None:
    guesser = table.guesser
    table.start_challenge("title")
    table.send(guesser, "bet")
    reply = table.play_and_judge("wrong")
    assert reply["players"][guesser]["cassettes"] == 2
    assert reply["result"]["cassette_lost"] is True
    assert table.position(guesser) == BOARD.index("title")


def test_invalid_bets_are_refused(table: Table) -> None:
    guesser, dj = table.guesser, table.dj
    table.assert_refused(guesser, "bet", "wrong_phase")  # before the roll
    table.start_challenge("artist")
    table.assert_refused(guesser, "bet", "invalid_bet", amount=2)
    table.send(guesser, "bet")
    table.assert_refused(guesser, "bet", "already_bet")
    table.send(dj, "play")
    table.assert_refused(guesser, "bet", "wrong_phase")  # after the clip started


def test_no_bet_without_cassettes(table: Table) -> None:
    guesser = table.guesser
    table.game.players[guesser].cassettes = 0
    table.start_challenge("artist")
    table.assert_refused(guesser, "bet", "no_cassettes")
    assert "bet" not in table.views[guesser]["allowed_actions"]


def test_bet_is_offered_with_one_cassette(table: Table) -> None:
    guesser = table.guesser
    table.game.players[guesser].cassettes = 1
    table.start_challenge("artist")
    assert "bet" in table.views[guesser]["allowed_actions"]


def test_cassettes_can_be_switched_off(make_table: TableFactory) -> None:
    table = make_table(cassettes=False).start()
    assert [p["cassettes"] for p in table.views[0]["players"]] == [0, 0]
    assert table.views[0]["cassettes_enabled"] is False
    table.start_challenge("artist")
    assert "bet" not in table.views[table.guesser]["allowed_actions"]
    table.assert_refused(table.guesser, "bet", "cassettes_disabled")


# ---- R11 blizzard ---------------------------------------------------------------------


def test_blizzard_dj_picks_one_of_four_categories(table: Table) -> None:
    guesser, dj = table.guesser, table.dj
    reply = table.roll_to("blizzard")
    assert reply["phase"] == "blizzard_pick"
    assert table.views[dj]["blizzard_options"] == ["artist", "title", "year", "intro_sprint"]
    assert "choose_category" in table.views[dj]["allowed_actions"]
    assert table.views[guesser]["allowed_actions"] == []
    table.assert_refused(guesser, "choose_category", "wrong_role", category="title")
    table.assert_refused(dj, "choose_category", "invalid_category", category="gift_box")
    table.assert_refused(dj, "choose_category", "invalid_category", category="christmas_bonus")
    table.assert_refused(dj, "choose_category", "invalid_category", category="blizzard")
    table.assert_refused(dj, "roll", "wrong_role")
    table.assert_refused(guesser, "roll", "wrong_phase")
    reply = table.send(dj, "choose_category", category="year")
    assert reply["phase"] == "betting"
    assert reply["category"] == "year"
    assert table.views[dj]["song"]["title"] in NORMAL_TITLES
    table.send(guesser, "bet")  # on Blizzard the guesser bets after the DJ selects
    reply = table.play_and_judge("exact")
    assert table.position(guesser) == BOARD.index("blizzard") + 6


def test_choose_category_outside_blizzard_is_refused(table: Table) -> None:
    table.start_challenge("artist")
    table.assert_refused(table.dj, "choose_category", "wrong_phase", category="title")


# ---- R12 end of game, rematch, song choice -------------------------------------------


def win_the_game(table: Table) -> dict[str, object]:
    table.game.players[table.guesser].position = 28
    table.rng.dice.append(1)
    table.send(table.guesser, "roll")
    return table.play_and_judge("exact")


def test_winning_move_ends_the_game_on_both_devices(table: Table) -> None:
    guesser, dj = table.guesser, table.dj
    win_the_game(table)
    for seat in (guesser, dj):
        view = table.views[seat]
        assert view["phase"] == "game_over"
        assert view["winner"] == guesser
        assert view["allowed_actions"] == ["rematch"]
        assert view["song"]["title"]
    table.assert_refused(guesser, "roll", "wrong_phase")
    table.assert_refused(dj, "continue", "wrong_phase")
    table.assert_refused(dj, "judge", "wrong_phase", result="exact")


def test_rematch_starts_a_new_game_after_both_agree(table: Table) -> None:
    win_the_game(table)
    used_before = set(table.game.used_song_ids)
    assert used_before
    table.game.deck = []
    table.game.players[0].cassettes = 1
    reply = table.send(0, "rematch")
    assert reply["phase"] == "game_over"
    assert reply["rematch"] == [0]
    table.send(0, "rematch")  # repeated vote has no effect
    assert table.views[1]["rematch"] == [0]
    reply = table.send(1, "rematch")
    assert reply["phase"] == "roll"
    assert reply["winner"] is None
    assert reply["rematch"] == []
    assert [p["position"] for p in reply["players"]] == [0, 0]
    assert [p["cassettes"] for p in reply["players"]] == [3, 3]
    assert len(table.game.deck) == 7
    assert table.game.used_song_ids >= used_before
    assert reply["turn"] == 1


def test_rematch_is_refused_during_a_game(table: Table) -> None:
    table.assert_refused(0, "rematch", "wrong_phase")


def song_titles_for_turns(table: Table, turns: int) -> list[str]:
    titles = []
    for _ in range(turns):
        table.start_challenge("artist")
        titles.append(table.views[table.dj]["song"]["title"])
        table.play_and_judge("wrong")
        table.finish_turn()
    return titles


def test_only_unused_good_or_unreviewed_songs_are_chosen(make_table: TableFactory) -> None:
    table = make_table().start()
    table.set_status("Ocelot Carnival", "broken")
    table.set_status("Narwhal Skyline", "needs_check")
    table.set_status("Walrus Moonlight", "good")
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


def test_next_song_marks_needs_check_and_keeps_category_and_bet(table: Table) -> None:
    guesser, dj = table.guesser, table.dj
    table.start_challenge("intro_sprint")
    failed = table.views[dj]["song"]["title"]
    table.send(guesser, "bet")
    table.send(dj, "play")
    table.send(dj, "next_stage")
    reply = table.send(dj, "next_song")
    assert reply["phase"] == "clip"
    assert reply["category"] == "intro_sprint"
    assert reply["bet"] is True
    assert reply["stage"] == 1
    assert table.views[dj]["song"]["title"] != failed
    assert_no_song_data(table.views[guesser])
    table.set_status(failed, "needs_check")  # idempotent; the server already did it
    stats = table.client.get("/api/songs/stats").json()
    assert stats["by_status"]["needs_check"] == 1


def test_no_song_left_ends_the_turn_without_a_move(table: Table) -> None:
    for song in FIXTURE_SONGS:
        table.set_status(song["title"], "broken")
    guesser = table.guesser
    reply = table.roll_to("artist")
    assert reply["notice"] == "no_songs"
    assert reply["phase"] == "roll"
    assert reply["turn"] == 2
    assert reply["guesser"] == 1 - guesser
    assert table.position(guesser) == BOARD.index("artist")
