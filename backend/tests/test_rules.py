"""Unit tests for the pure rule tables (T15, T22, T25, T26, T45 and move clamping)."""

from __future__ import annotations

import itertools

import pytest

from app.game import rules

CATEGORIES = {
    "artist",
    "title",
    "year",
    "intro_sprint",
    "christmas_bonus",
    "blizzard",
    "gift_box",
}


def test_board_has_30_squares_all_categories_and_four_gift_boxes() -> None:
    board = rules.build_board()
    assert len(board) == 31
    assert board[0] == "start"
    assert board[30] == "tree"
    squares = board[1:30]
    assert set(squares) == CATEGORIES
    assert squares.count("gift_box") == 4
    assert "gift_box" not in board[30:]
    assert all(a != b for a, b in itertools.pairwise(squares))


def test_board_order_is_fixed() -> None:
    assert rules.build_board() == rules.build_board()


@pytest.mark.parametrize(
    ("category", "result", "stage", "steps", "correct"),
    [
        ("artist", "correct", 1, 2, True),
        ("artist", "wrong", 1, 0, False),
        ("title", "correct", 1, 2, True),
        ("title", "wrong", 1, 0, False),
        ("year", "exact", 1, 3, True),
        ("year", "within_one", 1, 1, True),
        ("year", "wrong", 1, 0, False),
        ("intro_sprint", "correct", 1, 3, True),
        ("intro_sprint", "correct", 2, 2, True),
        ("intro_sprint", "correct", 3, 1, True),
        ("intro_sprint", "wrong", 3, 0, False),
        ("christmas_bonus", "correct", 1, 3, True),
        ("christmas_bonus", "wrong", 1, 0, False),
    ],
)
def test_base_move_table(category: str, result: str, stage: int, steps: int, correct: bool) -> None:
    outcome = rules.compute_move(category, result, stage, bet=False, double_dip=False)
    assert (outcome.steps, outcome.correct, outcome.doubled) == (steps, correct, False)


@pytest.mark.parametrize(("bet", "double_dip"), [(True, False), (False, True), (True, True)])
def test_bet_and_double_dip_double_once(bet: bool, double_dip: bool) -> None:
    outcome = rules.compute_move("title", "correct", 1, bet=bet, double_dip=double_dip)
    assert outcome.steps == 4
    assert outcome.doubled is True


def test_christmas_bonus_adds_one_before_doubling() -> None:
    outcome = rules.compute_move("christmas_bonus", "correct", 1, bet=True, double_dip=False)
    assert outcome.steps == 6


def test_wrong_answer_never_doubles() -> None:
    outcome = rules.compute_move("artist", "wrong", 1, bet=True, double_dip=True)
    assert (outcome.steps, outcome.doubled) == (0, False)


@pytest.mark.parametrize(
    ("category", "stage", "options"),
    [
        ("artist", 1, ("correct", "wrong")),
        ("title", 1, ("correct", "wrong")),
        ("christmas_bonus", 1, ("correct", "wrong")),
        ("year", 1, ("exact", "within_one", "wrong")),
        ("intro_sprint", 1, ("correct",)),
        ("intro_sprint", 2, ("correct",)),
        ("intro_sprint", 3, ("correct", "wrong")),
    ],
)
def test_judge_options(category: str, stage: int, options: tuple[str, ...]) -> None:
    assert rules.judge_options(category, stage) == options


@pytest.mark.parametrize(
    ("position", "delta", "expected"),
    [(29, 2, 30), (28, 3, 30), (28, 2, 30), (1, -2, 0), (0, -2, 0), (10, 2, 12)],
)
def test_move_position_is_clamped(position: int, delta: int, expected: int) -> None:
    assert rules.move_position(position, delta) == expected


def test_deck_has_seven_cards_or_six_without_cassettes() -> None:
    full = rules.build_deck(cassettes_enabled=True)
    assert len(full) == 7 == len(set(full))
    assert "mixtape_thief" in full
    reduced = rules.build_deck(cassettes_enabled=False)
    assert len(reduced) == 6
    assert "mixtape_thief" not in reduced
    assert set(reduced) == set(full) - {"mixtape_thief"}
