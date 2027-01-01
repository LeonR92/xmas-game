"""A3 gift box and the 3-card deck (T82 to T89)."""

from __future__ import annotations

import pytest

from app.game import rules, service_layer, views
from tests.support import Table, assert_no_song_data

CARDS = {"sleigh_boost", "double_dip", "encore"}
GIFT_SQUARE = 4


def test_an_answer_that_ends_on_a_gift_box_opens_one_card_after_the_reveal(table: Table) -> None:
    """T82"""
    guesser, dj = table.guesser, table.dj
    table.force_card("sleigh_boost")
    table.turn_at(3)
    reply = table.judge("none")
    assert reply["phase"] == "reveal"
    assert reply["gift_card"] is None  # the reveal comes first
    assert reply["result"]["end"] == GIFT_SQUARE
    assert len(table.game.deck) == 3
    reply = table.finish_turn()
    assert reply["phase"] == "gift"
    for seat in (guesser, dj):
        assert table.views[seat]["gift_card"] == "sleigh_boost"
        assert table.views[seat]["allowed_actions"] == ["continue"]
    assert table.position(guesser) == GIFT_SQUARE + 2  # the effect applies at once
    assert len(table.game.deck) == 2
    turn = table.game.turn.number
    reply = table.send(dj, "continue")  # either player ends the gift turn
    assert reply["turn"] == turn + 1
    assert reply["guesser"] == dj
    assert reply["phase"] == "clip"
    assert reply["gift_card"] is None


def test_a_gift_card_hides_the_song_of_the_next_turn_from_its_guesser(table: Table) -> None:
    """T82, R5: the next turn is a fresh clip. The new guesser gets no song data."""
    table.land_on_gift("sleigh_boost")
    table.finish_turn()
    assert_no_song_data(table.views[table.guesser])


@pytest.mark.parametrize(("start", "result"), [(1, "both"), (2, "one"), (3, "none"), (8, "both")])
def test_each_way_of_ending_on_the_gift_box_opens_a_card(
    table: Table, start: int, result: str
) -> None:
    """T82"""
    table.turn_at(start)
    table.judge(result)
    assert table.position(table.guesser) in {4, 11}
    assert table.finish_turn()["phase"] == "gift"


def test_passing_a_gift_box_opens_no_card(table: Table) -> None:
    """T83"""
    guesser = table.guesser
    table.turn_at(2)
    table.judge("both")  # 2 -> 5 passes square 4
    assert table.position(guesser) == 5
    reply = table.finish_turn()
    assert reply["phase"] == "clip"
    assert reply["gift_card"] is None
    assert len(table.game.deck) == 3


def test_a_wrong_answer_that_ends_on_a_gift_box_still_opens_a_card(table: Table) -> None:
    """T82: "none" moves 1 square, so it can end on a Gift box as well."""
    assert table.land_on_gift()["phase"] == "gift"


def patched_board(monkeypatch: pytest.MonkeyPatch, *gift_squares: int) -> None:
    board = list(rules.build_board())
    for square in gift_squares:
        board[square] = "gift_box"
    # The engine and the state views must see the same board.
    monkeypatch.setattr(service_layer, "BOARD", tuple(board))
    monkeypatch.setattr(views, "BOARD", tuple(board))


def test_a_card_move_that_ends_on_a_gift_box_opens_no_second_card(
    table: Table, monkeypatch: pytest.MonkeyPatch
) -> None:
    """T84: the real layout has no two Gift boxes 2 squares apart, so square 6 becomes one."""
    patched_board(monkeypatch, 6)
    guesser = table.guesser
    table.force_card("sleigh_boost")
    table.turn_at(3)
    table.judge("none")
    reply = table.finish_turn()
    assert reply["phase"] == "gift"
    assert reply["gift_card"] == "sleigh_boost"
    assert table.position(guesser) == 6  # on a Gift box square after the card move
    assert reply["players"][guesser]["square_category"] == "gift_box"
    assert len(table.game.deck) == 2  # exactly one card was drawn
    assert reply["song"] is None
    reply = table.finish_turn()
    assert reply["phase"] == "clip"  # the turn ends, no second card
    assert reply["gift_card"] is None
    assert len(table.game.deck) == 2


@pytest.mark.parametrize("gift_square", [28, 29])
def test_sleigh_boost_reaching_or_passing_30_wins(
    table: Table, monkeypatch: pytest.MonkeyPatch, gift_square: int
) -> None:
    """T85: no real Gift box is within 2 squares of 30, so the board is patched."""
    patched_board(monkeypatch, gift_square)
    guesser = table.guesser
    table.force_card("sleigh_boost")
    table.turn_at(gift_square - 1)
    table.judge("none")
    reply = table.finish_turn()
    assert reply["phase"] == "game_over"
    assert reply["winner"] == guesser
    assert reply["allowed_actions"] == ["rematch", "like"]
    assert table.position(guesser) == 30


def test_double_dip_waits_for_both_or_one_and_is_used_once(table: Table) -> None:
    """T86: the badge shows, "none" moves 1 and keeps it, "one" moves 4 and clears it."""
    guesser = table.guesser
    table.land_on_gift("double_dip")
    for seat in (0, 1):
        assert table.views[seat]["players"][guesser]["double_dip"] is True
        assert table.views[seat]["players"][1 - guesser]["double_dip"] is False
    table.finish_turn()  # the gift turn ends
    table.play_turn("none")  # the other player's turn
    assert table.guesser == guesser
    table.turn_at(5)
    reply = table.judge("none")
    assert reply["result"]["steps"] == 1  # not doubled
    assert reply["players"][guesser]["double_dip"] is True  # and not used up
    table.finish_turn()
    table.play_turn("none")
    table.turn_at(5)
    reply = table.judge("one")
    assert reply["result"]["steps"] == 4
    assert table.position(guesser) == 9
    assert reply["players"][guesser]["double_dip"] is False


def test_double_dip_does_not_stack(table: Table) -> None:
    """T86, G4: a second Double dip is still one badge and one doubling."""
    guesser = table.guesser
    table.game.players[guesser].double_dip = True
    table.land_on_gift("double_dip")
    assert table.game.players[guesser].double_dip is True
    table.finish_turn()
    table.play_turn("none")
    table.turn_at(5)
    reply = table.judge("both")
    assert reply["result"]["steps"] == 6


def test_double_dip_on_a_christmas_square_doubles_the_christmas_extra(table: Table) -> None:
    """T87: (3 + 1) x 2 = 8."""
    guesser = table.guesser
    table.game.players[guesser].double_dip = True
    table.turn_at(14)
    reply = table.judge("both")
    assert reply["result"]["steps"] == 8
    assert table.position(guesser) == 22


def test_encore_keeps_the_same_guesser_and_dj_for_one_more_turn(table: Table) -> None:
    """T88"""
    guesser, dj = table.guesser, table.dj
    reply = table.land_on_gift("encore")
    assert reply["gift_card"] == "encore"
    reply = table.finish_turn()
    assert reply["guesser"] == guesser
    assert reply["dj"] == dj
    assert table.views[guesser]["you"]["role"] == "guesser"
    assert table.views[dj]["you"]["role"] == "dj"
    assert reply["turn"] == 2
    assert reply["phase"] == "clip"
    assert table.game.pending_skips == 0
    table.play_turn("none", position=12)  # the extra turn, then roles swap as usual
    assert table.game.turn.guesser == dj


def test_two_encores_give_two_extra_turns(table: Table) -> None:
    """T88: the existing skip counter adds up."""
    guesser = table.guesser
    table.game.pending_skips = 1
    table.land_on_gift("encore")
    assert table.game.pending_skips == 2
    table.finish_turn()
    assert table.game.turn.guesser == guesser
    assert table.game.pending_skips == 1


def draw_cards(table: Table, count: int) -> list[str]:
    cards = []
    for _ in range(count):
        reply = table.land_on_gift()
        assert reply["phase"] == "gift", reply
        cards.append(reply["gift_card"])
        table.finish_turn()
    return cards


def test_deck_is_drawn_without_replacement_then_reshuffled(table: Table) -> None:
    """T89: 3 distinct cards, the 4th draw comes from a new full deck."""
    assert len(table.game.deck) == 3
    assert set(table.game.deck) == CARDS
    cards = draw_cards(table, 4)
    assert set(cards[:3]) == CARDS
    assert len(set(cards[:3])) == 3
    assert cards[3] in CARDS
    assert len(table.game.deck) == 2  # a fresh full deck minus the fourth card
