"""In-memory game state. Plain data, no behavior."""

from dataclasses import dataclass, field
from enum import StrEnum

from app.game.rules import Card, Category


class Phase(StrEnum):
    WAITING = "waiting"
    ROLL = "roll"
    BLIZZARD_PICK = "blizzard_pick"
    BETTING = "betting"
    CLIP = "clip"
    REVEAL = "reveal"
    GIFT = "gift"
    GAME_OVER = "game_over"


@dataclass
class SongInfo:
    id: int
    artist: str
    title: str
    year: int
    video_id: str
    start_seconds: int
    fallback_url: str


@dataclass
class MissedSong:
    song: SongInfo
    category: Category


@dataclass
class Player:
    position: int = 0
    cassettes: int = 0
    double_dip: bool = False
    last_missed: MissedSong | None = None


@dataclass
class MoveResult:
    result: str
    steps: int
    start: int
    end: int
    cassette_lost: bool


@dataclass
class Turn:
    number: int
    guesser: int
    phase: Phase = Phase.ROLL
    last_roll: int | None = None
    square_category: str | None = None
    category: Category | None = None
    stage: int = 1
    bet: bool = False
    song: SongInfo | None = None
    card: Card | None = None
    result: MoveResult | None = None
    retry: MissedSong | None = None
    notice: str | None = None


@dataclass
class GameState:
    players: list[Player]
    deck: list[Card]
    turn: Turn
    cassettes_enabled: bool
    pending_skips: int = 0
    winner: int | None = None
    rematch: set[int] = field(default_factory=set)
    used_song_ids: set[int] = field(default_factory=set)
