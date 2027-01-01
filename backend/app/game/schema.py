"""WebSocket messages and the per-seat state payload."""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from app.game.exceptions import InvalidMessage
from app.rooms.exceptions import Unauthorized


class Hello(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["hello"]
    token: str


class Ping(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["ping"]


class Judge(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["judge"]
    turn: int
    result: str


class NextSong(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["next_song"]
    turn: int


class Continue(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["continue"]
    turn: int


class GiveUp(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["give_up"]
    turn: int


class Like(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["like"]
    turn: int
    liked: bool


class Rematch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["rematch"]


AnyClientMessage = Ping | Judge | GiveUp | NextSong | Continue | Like | Rematch
ClientMessage = Annotated[AnyClientMessage, Field(discriminator="type")]
CLIENT_MESSAGE_ADAPTER: TypeAdapter[ClientMessage] = TypeAdapter(ClientMessage)


def parse_hello(raw: Any) -> Hello:
    try:
        return Hello.model_validate(raw)
    except ValidationError as error:
        raise Unauthorized from error


def parse_client_message(raw: Any) -> AnyClientMessage:
    try:
        return CLIENT_MESSAGE_ADAPTER.validate_python(raw)
    except ValidationError as error:
        raise InvalidMessage from error


class YouView(BaseModel):
    seat: int
    role: Literal["guesser", "dj"] | None


class PlayerView(BaseModel):
    seat: int
    name: str
    connected: bool
    position: int
    square_category: str
    double_dip: bool


class DjSongView(BaseModel):
    title: str
    artist: str
    year: int
    video_id: str
    fallback_url: str
    start_seconds: int
    clip_start_seconds: int
    clip_duration_seconds: int


class RevealSongView(BaseModel):
    title: str
    artist: str
    year: int


class LikedSongView(BaseModel):
    title: str
    artist: str
    year: int
    url: str


class ResultView(BaseModel):
    result: str
    steps: int
    start: int
    end: int


class StateView(BaseModel):
    type: Literal["state"] = "state"
    code: str
    you: YouView
    players: list[PlayerView]
    phase: str
    turn: int
    guesser: int | None
    dj: int | None
    square_category: str | None
    gift_card: str | None
    allowed_actions: list[str]
    judge_options: list[str]
    song: DjSongView | RevealSongView | None
    result: ResultView | None
    winner: int | None
    rematch: list[int]
    notice: str | None
    liked: bool
    liked_songs: list[LikedSongView]


def error_payload(code: str, message: str) -> dict[str, str]:
    return {"type": "error", "code": code, "message": message}
