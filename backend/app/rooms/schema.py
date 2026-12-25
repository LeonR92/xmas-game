from typing import Annotated

from pydantic import BaseModel, StringConstraints

from app.songs.schema import Era

PlayerName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]


class NameRequest(BaseModel):
    name: PlayerName


class CreateRoomRequest(NameRequest):
    era: Era = Era.MIX


class SeatResponse(BaseModel):
    code: str
    seat: int
    name: str
    token: str
