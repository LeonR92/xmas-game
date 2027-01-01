"""R1 and R2: the guesser gives up a song."""

from __future__ import annotations

import pytest

from app.game import rules
from tests.support import Table, assert_no_song_data


def test_the_guesser_gives_up_and_both_see_the_song_and_the_result(table: Table) -> None:
    guesser, dj = table.guesser, table.dj
    table.turn_at(5)
    title = table.views[dj]["song"]["title"]
    reply = table.send(guesser, "give_up")
    assert reply["type"] == "state", reply
    for seat in (guesser, dj):
        view = table.views[seat]
        assert view["phase"] == "reveal"
        assert view["song"]["title"] == title
        assert view["result"] == {"result": "gave_up", "steps": 1, "start": 5, "end": 6}
    assert table.position(guesser) == 6


def test_only_the_guesser_may_give_up_and_only_during_the_clip(table: Table) -> None:
    guesser, dj = table.guesser, table.dj
    assert table.views[guesser]["allowed_actions"] == ["give_up"]
    assert "give_up" not in table.views[dj]["allowed_actions"]
    assert_no_song_data(table.views[guesser])
    table.assert_refused(dj, "give_up", "wrong_role")
    table.assert_refused(guesser, "give_up", "stale_turn", turn=99)
    table.judge("both")
    table.assert_refused(guesser, "give_up", "wrong_phase")


def test_the_first_of_judge_and_give_up_counts_and_the_piece_moves_once(table: Table) -> None:
    guesser, dj = table.guesser, table.dj
    table.turn_at(5)
    table.send(guesser, "give_up")
    table.assert_refused(dj, "judge", "wrong_phase", result="both")
    assert table.position(guesser) == 6
    table.finish_turn()
    guesser, dj = table.guesser, table.dj
    table.turn_at(5)
    table.judge("both")
    table.assert_refused(guesser, "give_up", "wrong_phase")
    assert table.position(guesser) == 8


def test_the_dj_cannot_judge_gave_up(table: Table) -> None:
    assert table.views[table.dj]["judge_options"] == ["both", "one", "none"]
    table.assert_refused(table.dj, "judge", "invalid_result", result="gave_up")


def test_giving_up_on_a_christmas_square_gives_no_extra_and_keeps_double_dip(
    table: Table,
) -> None:
    guesser = table.guesser
    table.game.players[guesser].double_dip = True
    table.turn_at(7)
    table.send(guesser, "give_up")
    assert table.position(guesser) == 8
    assert table.game.players[guesser].double_dip is True
    outcome = rules.compute_move("christmas_bonus", "gave_up", double_dip=True)
    assert (outcome.steps, outcome.doubled) == (1, False)


@pytest.mark.parametrize("card", ["sleigh_boost", "encore"])
def test_giving_up_onto_a_gift_box_opens_a_card(table: Table, card: str) -> None:
    guesser, dj = table.guesser, table.dj
    table.force_card(card)
    table.turn_at(3)
    table.send(guesser, "give_up")
    reply = table.finish_turn()
    assert reply["phase"] == "gift"
    assert reply["gift_card"] == card
    reply = table.send(dj, "continue")
    assert reply["guesser"] == (guesser if card == "encore" else dj)


def test_giving_up_swaps_the_roles_for_the_next_turn(table: Table) -> None:
    guesser, dj = table.guesser, table.dj
    table.send(guesser, "give_up")
    assert table.finish_turn()["guesser"] == dj


def test_giving_up_onto_the_tree_wins(table: Table) -> None:
    guesser = table.guesser
    table.turn_at(29)
    reply = table.send(guesser, "give_up")
    assert reply["phase"] == "game_over"
    assert reply["winner"] == guesser
    assert table.position(guesser) == 30
