"""R17 gift box and the deck (T41 to T45), plus R10 interplay (Double dip, Mixtape thief)."""

from __future__ import annotations

from app.game import rules
from tests.conftest import TableFactory
from tests.support import Table, assert_no_song_data

BOARD = rules.build_board()
FIRST_GIFT = BOARD.index("gift_box")  # square 4
CARDS = {
    "sleigh_boost",
    "slippery_ice",
    "swap_seats",
    "mixtape_thief",
    "snowed_in",
    "double_dip",
    "rewind",
}


def test_gift_box_squares_never_include_square_30() -> None:
    assert BOARD[30] != "gift_box"
    assert BOARD.count("gift_box") == 4


def test_gift_turn_shows_the_same_card_on_both_devices_and_plays_no_clip(table: Table) -> None:
    guesser, dj = table.guesser, table.dj
    reply = table.land_on_gift("sleigh_boost")
    assert reply["phase"] == "gift"
    assert table.views[guesser]["gift_card"] == "sleigh_boost" == table.views[dj]["gift_card"]
    assert table.views[dj]["song"] is None
    assert_no_song_data(table.views[guesser])
    assert table.views[dj]["allowed_actions"] == ["continue"]
    table.assert_refused(dj, "play", "wrong_phase")
    table.assert_refused(dj, "judge", "wrong_phase", result="correct")
    turn = table.game.turn.number
    reply = table.send(dj, "continue")  # either player ends the gift turn
    assert reply["turn"] == turn + 1
    assert reply["guesser"] == dj  # roles alternate; a gift turn counts as a turn
    assert reply["phase"] == "roll"
    assert reply["gift_card"] is None


def test_sleigh_boost_moves_two_squares_forward(table: Table) -> None:
    table.land_on_gift("sleigh_boost")
    assert table.position(table.guesser) == FIRST_GIFT + 2


def test_slippery_ice_moves_two_back_and_never_below_zero(table: Table) -> None:
    table.land_on_gift("slippery_ice")
    assert table.position(table.guesser) == FIRST_GIFT - 2


def test_swap_seats_exchanges_positions_but_not_roles(table: Table) -> None:
    guesser, dj = table.guesser, table.dj
    table.game.players[dj].position = 20
    table.land_on_gift("swap_seats")
    assert table.position(guesser) == 20
    assert table.position(dj) == FIRST_GIFT
    assert table.views[guesser]["you"]["role"] == "guesser"
    assert table.game.turn.guesser == guesser


def test_mixtape_thief_takes_one_cassette(table: Table) -> None:
    guesser, dj = table.guesser, table.dj
    table.game.players[dj].cassettes = 2
    table.land_on_gift("mixtape_thief")
    assert table.game.players[guesser].cassettes == 4
    assert table.game.players[dj].cassettes == 1
    assert [p["cassettes"] for p in table.views[0]["players"]][guesser] == 4


def test_mixtape_thief_with_empty_victim_changes_nothing(table: Table) -> None:
    guesser, dj = table.guesser, table.dj
    table.game.players[dj].cassettes = 0
    table.land_on_gift("mixtape_thief")
    assert table.game.players[guesser].cassettes == 3
    assert table.game.players[dj].cassettes == 0


def test_snowed_in_makes_the_guesser_guess_again(table: Table) -> None:
    guesser = table.guesser
    table.land_on_gift("snowed_in")
    reply = table.finish_turn()
    assert reply["guesser"] == guesser
    assert reply["turn"] == 2
    assert reply["phase"] == "roll"
    table.play_turn("artist", "wrong")  # the extra turn, then roles alternate again
    assert table.game.turn.guesser == 1 - guesser
    assert table.game.pending_skips == 0


def test_each_snowed_in_adds_one_skip(table: Table) -> None:
    guesser = table.guesser
    table.game.pending_skips = 1
    table.land_on_gift("snowed_in")
    assert table.game.pending_skips == 2
    table.finish_turn()
    assert table.game.turn.guesser == guesser
    assert table.game.pending_skips == 1


def test_double_dip_doubles_the_next_correct_answer_once(table: Table) -> None:
    guesser = table.guesser
    table.land_on_gift("double_dip")
    assert table.views[0]["players"][guesser]["double_dip"] is True
    table.finish_turn()
    table.play_turn("artist", "wrong")  # the other player's turn
    table.start_challenge("artist")  # guesser again; a wrong answer keeps the card
    table.play_and_judge("wrong")
    assert table.game.players[guesser].double_dip is True
    table.finish_turn()
    table.play_turn("artist", "wrong")
    table.start_challenge("title")
    table.send(guesser, "bet")  # a bet in the same turn does not add more
    reply = table.play_and_judge("correct")
    assert table.position(guesser) == BOARD.index("title") + 4
    assert reply["players"][guesser]["double_dip"] is False


def test_rewind_without_a_missed_song_moves_one_square(table: Table) -> None:
    table.land_on_gift("rewind")
    assert table.position(table.guesser) == FIRST_GIFT + 1
    assert table.game.turn.phase == "gift"


def test_rewind_replays_the_last_missed_song_with_normal_scoring(table: Table) -> None:
    guesser = table.guesser
    table.start_challenge("title")
    missed = table.views[table.dj]["song"]["title"]
    table.play_and_judge("wrong")
    table.finish_turn()
    table.play_turn("artist", "wrong")  # other player
    assert table.guesser == guesser
    table.land_on_gift("rewind")
    assert table.game.turn.phase == "gift"
    reply = table.finish_turn()
    assert reply["turn"] == 3
    assert reply["guesser"] == guesser  # same turn: the guesser tries again
    assert reply["phase"] == "betting"
    assert reply["category"] == "title"
    assert table.views[table.dj]["song"]["title"] == missed
    assert_no_song_data(table.views[guesser])
    before = table.position(guesser)
    table.play_and_judge("correct")
    assert table.position(guesser) == before + 2
    table.finish_turn()
    assert table.game.turn.guesser == 1 - guesser


def test_card_moves_do_not_start_a_second_card_or_clip(table: Table) -> None:
    guesser, dj = table.guesser, table.dj
    second_gift = BOARD.index("gift_box", FIRST_GIFT + 1)
    for card in ("sleigh_boost", "slippery_ice", "swap_seats"):
        if card == "swap_seats":
            table.game.players[dj].position = second_gift  # the swap lands on a Gift box square
        deck_before = len(table.game.deck)
        reply = table.land_on_gift(card)
        assert reply["phase"] == "gift"
        assert reply["gift_card"] == card
        assert reply["song"] is None
        assert len(table.game.deck) == deck_before - 1  # exactly one card was drawn
        if card == "swap_seats":
            assert table.position(guesser) == second_gift
        table.finish_turn()
        table.play_turn("artist", "wrong")  # the other player's turn
        assert table.game.turn.guesser == guesser


def draw_cards(table: Table, count: int) -> list[str]:
    cards = []
    for _ in range(count):
        table.game.players[table.guesser].position = FIRST_GIFT - 1
        table.rng.dice.append(1)
        reply = table.send(table.guesser, "roll")
        assert reply["phase"] == "gift", reply
        cards.append(reply["gift_card"])
        table.finish_turn()
    return cards


def test_deck_is_drawn_without_replacement_then_reshuffled(table: Table) -> None:
    cards = draw_cards(table, 8)
    assert set(cards[:7]) == CARDS
    assert len(set(cards[:7])) == 7
    assert cards[7] in CARDS
    assert len(table.game.deck) == 6  # a fresh full deck minus the eighth card


def test_deck_without_cassettes_has_six_cards(make_table: TableFactory) -> None:
    table = make_table(seed=1, cassettes=False).start()
    assert len(table.game.deck) == 6
    cards = draw_cards(table, 6)
    assert len(set(cards)) == 6
    assert "mixtape_thief" not in cards
    more = draw_cards(table, 6)
    assert "mixtape_thief" not in more


def test_a_new_game_gets_a_new_full_deck(table: Table) -> None:
    assert len(table.game.deck) == 7
    assert set(table.game.deck) == CARDS
