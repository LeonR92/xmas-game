"""Pure game rules: board, move table and the gift card deck. No I/O, no clock."""

from dataclasses import dataclass
from enum import StrEnum


class Category(StrEnum):
    SONG = "song"
    CHRISTMAS_BONUS = "christmas_bonus"
    GIFT_BOX = "gift_box"


class Card(StrEnum):
    SLEIGH_BOOST = "sleigh_boost"
    DOUBLE_DIP = "double_dip"
    ENCORE = "encore"


START_SQUARE = 0
TREE_SQUARE = 30
NORMAL_CLIP_SECONDS = 30
GIFT_SQUARES = (4, 11, 18, 24)
CHRISTMAS_SQUARES = (7, 14, 21, 27)

BASE_STEPS = {"both": 3, "one": 2, "none": 1}
JUDGE_OPTIONS = tuple(BASE_STEPS)
GAVE_UP = "gave_up"  # sent by the guesser, so it is not a judge option; it moves like "none"
CHRISTMAS_EXTRA_STEPS = 1


def build_board() -> tuple[str, ...]:
    """31 entries: index 0 is "start", 1 to 29 the squares, 30 is "tree"."""

    def square(number: int) -> Category:
        if number in GIFT_SQUARES:
            return Category.GIFT_BOX
        if number in CHRISTMAS_SQUARES:
            return Category.CHRISTMAS_BONUS
        return Category.SONG

    return ("start", *(square(n).value for n in range(1, TREE_SQUARE)), "tree")


@dataclass(frozen=True)
class MoveOutcome:
    steps: int
    doubled: bool


def compute_move(square_category: str, result: str, *, double_dip: bool) -> MoveOutcome:
    """Base steps, plus 1 on a Christmas square for "both" and "one", doubled by Double dip.

    Double dip doubles the whole move and is used up only by "both" and "one".
    """
    steps = BASE_STEPS["none" if result == GAVE_UP else result]
    scored = result in {"both", "one"}
    if scored and square_category == Category.CHRISTMAS_BONUS:
        steps += CHRISTMAS_EXTRA_STEPS
    doubled = scored and double_dip
    return MoveOutcome(steps=steps * 2 if doubled else steps, doubled=doubled)


def move_position(position: int, delta: int) -> int:
    return max(START_SQUARE, min(TREE_SQUARE, position + delta))


def build_deck() -> list[Card]:
    return list(Card)
