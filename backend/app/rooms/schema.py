from typing import Annotated

from pydantic import BaseModel, StringConstraints

PlayerName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]


class NameRequest(BaseModel):
    name: PlayerName


class SeatResponse(BaseModel):
    code: str
    seat: int
    name: str
    token: str
