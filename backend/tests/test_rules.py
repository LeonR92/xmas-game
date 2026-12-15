"""Unit tests for the pure rule tables (T74, T75, T79, T86, T87, T89 and move clamping)."""

from __future__ import annotations

import itertools
import re
from pathlib import Path

import pytest

from app.game import rules
from app.game.service_layer import SLEIGH_BOOST_STEPS

GIFT_SQUARES = (4, 11, 18, 24)
CHRISTMAS_SQUARES = (7, 14, 21, 27)


def test_board_layout_is_the_golden_list() -> None:
    """T79: squares 1 to 29 use the D27 layout. No old category is left."""
    board = rules.build_board()
    assert len(board) == 31
    assert board[0] == "start"
    assert board[30] == "tree"
    expected = ["song"] * 29
    for square in GIFT_SQUARES:
        expected[square - 1] = "gift_box"
    for square in CHRISTMAS_SQUARES:
        expected[square - 1] = "christmas_bonus"
    assert list(board[1:30]) == expected
    assert set(board[1:30]) == {"song", "christmas_bonus", "gift_box"}
    assert board[1:30].count("song") == 21


def test_no_two_special_squares_touch_and_the_tree_is_no_gift_box() -> None:
    board = rules.build_board()
    special = [i for i, kind in enumerate(board[1:30], start=1) if kind != "song"]
    assert all(b - a > 1 for a, b in itertools.pairwise(special))
    assert "gift_box" not in board[30:]


def test_board_order_is_fixed() -> None:
    assert rules.build_board() == rules.build_board()


@pytest.mark.parametrize(
    ("square", "result", "steps"),
    [
        ("song", "both", 3),
        ("song", "one", 2),
        ("song", "none", 1),
        ("start", "both", 3),
        ("start", "one", 2),
        ("start", "none", 1),
        ("christmas_bonus", "both", 4),
        ("christmas_bonus", "one", 3),
        ("christmas_bonus", "none", 1),
    ],
)
def test_move_table(square: str, result: str, steps: int) -> None:
    """T74, T75: 3 / 2 / 1 squares, and +1 on a Christmas square for both and one."""
    outcome = rules.compute_move(square, result, double_dip=False)
    assert (outcome.steps, outcome.doubled) == (steps, False)


@pytest.mark.parametrize(
    ("square", "result", "steps", "doubled"),
    [
        ("song", "both", 6, True),
        ("song", "one", 4, True),
        ("song", "none", 1, False),
        ("christmas_bonus", "both", 8, True),  # (3 + 1) x 2, T87
        ("christmas_bonus", "one", 6, True),
        ("christmas_bonus", "none", 1, False),
    ],
)
def test_double_dip_doubles_the_whole_move_and_only_for_both_and_one(
    square: str, result: str, steps: int, doubled: bool
) -> None:
    """T86, T87: the Christmas extra is doubled too; "none" neither doubles nor consumes."""
    outcome = rules.compute_move(square, result, double_dip=True)
    assert (outcome.steps, outcome.doubled) == (steps, doubled)


def test_the_judge_options_are_both_one_none() -> None:
    assert rules.JUDGE_OPTIONS == ("both", "one", "none")


@pytest.mark.parametrize(
    ("position", "delta", "expected"),
    [(29, 2, 30), (28, 3, 30), (27, 8, 30), (29, 1, 30), (10, 2, 12), (0, 3, 3)],
)
def test_move_position_stops_on_30(position: int, delta: int, expected: int) -> None:
    assert rules.move_position(position, delta) == expected


def test_the_deck_has_exactly_the_three_cards() -> None:
    """T89"""
    deck = rules.build_deck()
    assert sorted(deck) == ["double_dip", "encore", "sleigh_boost"]
    assert len(deck) == 3


def test_the_rules_dialog_numbers_match_the_server() -> None:
    """A4: the web rules dialog reads web/app/utils/rules.ts. Those numbers must be the ones
    the server applies, or the dialog explains a different game."""
    source = (Path(__file__).parents[2] / "web/app/utils/rules.ts").read_text()
    constant = source[source.index("export const RULES") :]

    def number(name: str) -> int:
        match = re.search(rf"\b{name}: (\d+)", constant)
        assert match, f"{name} is missing in RULES"
        return int(match.group(1))

    assert {result: number(result) for result in rules.BASE_STEPS} == rules.BASE_STEPS
    assert number("christmasExtra") == rules.CHRISTMAS_EXTRA_STEPS
    assert number("sleighBoost") == SLEIGH_BOOST_STEPS
    assert "treeSquare: TREE_SQUARE" in constant
