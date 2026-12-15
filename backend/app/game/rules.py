"""Pure game rules: board, move tables and the gift card deck. No I/O, no clock."""

from dataclasses import dataclass
from enum import StrEnum


class Category(StrEnum):
    ARTIST = "artist"
    TITLE = "title"
    YEAR = "year"
    INTRO_SPRINT = "intro_sprint"
    CHRISTMAS_BONUS = "christmas_bonus"
    BLIZZARD = "blizzard"
    GIFT_BOX = "gift_box"


class Card(StrEnum):
    SLEIGH_BOOST = "sleigh_boost"
    SLIPPERY_ICE = "slippery_ice"
    SWAP_SEATS = "swap_seats"
    MIXTAPE_THIEF = "mixtape_thief"
    SNOWED_IN = "snowed_in"
    DOUBLE_DIP = "double_dip"
    REWIND = "rewind"


START_SQUARE = 0
TREE_SQUARE = 30
STARTING_CASSETTES = 3
NORMAL_CLIP_SECONDS = 30
INTRO_STAGE_SECONDS = {1: 1, 2: 3, 3: 7}
LAST_INTRO_STAGE = 3
BLIZZARD_OPTIONS = (
    Category.ARTIST,
    Category.TITLE,
    Category.YEAR,
    Category.INTRO_SPRINT,
)

ART, TIT, YEA = Category.ARTIST, Category.TITLE, Category.YEAR
INT, XMS = Category.INTRO_SPRINT, Category.CHRISTMAS_BONUS
BLZ, GFT = Category.BLIZZARD, Category.GIFT_BOX

# Squares 1 to 29. Fixed and mixed: all categories, 4 Gift boxes, no equal neighbours.
# fmt: off
LAYOUT: tuple[Category, ...] = (
    ART, TIT, YEA, GFT, INT, XMS, ART, BLZ, TIT, YEA,
    INT, GFT, ART, XMS, TIT, BLZ, YEA, INT, GFT, ART,
    TIT, BLZ, YEA, XMS, GFT, INT, ART, TIT, YEA,
)
# fmt: on


def build_board() -> tuple[str, ...]:
    """31 entries: index 0 is "start", 1 to 29 the categories, 30 is "tree"."""
    return ("start", *(category.value for category in LAYOUT), "tree")


@dataclass(frozen=True)
class MoveOutcome:
    correct: bool
    steps: int
    doubled: bool


YEAR_STEPS = {"exact": 3, "within_one": 1}
INTRO_STEPS = {1: 3, 2: 2, 3: 1}
CHRISTMAS_EXTRA_STEPS = 1
SIMPLE_CORRECT_STEPS = 2


def judge_options(category: str, stage: int) -> tuple[str, ...]:
    match Category(category):
        case Category.YEAR:
            return ("exact", "within_one", "wrong")
        case Category.INTRO_SPRINT:
            return ("correct", "wrong") if stage >= LAST_INTRO_STAGE else ("correct",)
        case _:
            return ("correct", "wrong")


def base_steps(category: str, result: str, stage: int) -> int:
    match Category(category):
        case Category.YEAR:
            return YEAR_STEPS.get(result, 0)
        case Category.INTRO_SPRINT:
            return INTRO_STEPS[stage] if result == "correct" else 0
        case Category.CHRISTMAS_BONUS:
            return SIMPLE_CORRECT_STEPS + CHRISTMAS_EXTRA_STEPS if result == "correct" else 0
        case _:
            return SIMPLE_CORRECT_STEPS if result == "correct" else 0


def compute_move(
    category: str, result: str, stage: int, *, bet: bool, double_dip: bool
) -> MoveOutcome:
    """Base move plus the Christmas bonus, then doubled once for a bet or Double dip."""
    steps = base_steps(category, result, stage)
    correct = steps > 0
    doubled = correct and (bet or double_dip)
    return MoveOutcome(correct=correct, steps=steps * 2 if doubled else steps, doubled=doubled)


def move_position(position: int, delta: int) -> int:
    return max(START_SQUARE, min(TREE_SQUARE, position + delta))


def build_deck(*, cassettes_enabled: bool) -> list[Card]:
    return [card for card in Card if cassettes_enabled or card is not Card.MIXTAPE_THIEF]


def clip_seconds(category: str, stage: int) -> int:
    if Category(category) is Category.INTRO_SPRINT:
        return INTRO_STAGE_SECONDS[stage]
    return NORMAL_CLIP_SECONDS
