"""In-memory game state. Plain data, no behavior."""

from dataclasses import dataclass, field
from enum import StrEnum

from app.game.rules import Card
from app.songs.schema import Era


class Phase(StrEnum):
    WAITING = "waiting"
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
class Player:
    position: int = 0
    double_dip: bool = False


@dataclass
class MoveResult:
    result: str
    steps: int
    start: int
    end: int


@dataclass
class Turn:
    number: int
    guesser: int
    square_category: str
    phase: Phase = Phase.CLIP
    song: SongInfo | None = None
    card: Card | None = None
    result: MoveResult | None = None
    notice: str | None = None


@dataclass
class GameState:
    players: list[Player]
    deck: list[Card]
    turn: Turn
    era: Era = Era.MIX
    pending_skips: int = 0
    winner: int | None = None
    rematch: set[int] = field(default_factory=set)
    used_song_ids: set[int] = field(default_factory=set)
    # One dict per seat: song id to song, in the order of liking. Kept over rematches.
    likes: list[dict[int, SongInfo]] = field(default_factory=lambda: [{}, {}])
