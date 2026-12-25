"""Rooms: codes, seats and seat tokens. Rooms live in memory and expire after inactivity."""

import re
import secrets
from collections.abc import Callable
from dataclasses import dataclass, field
from random import Random
from typing import Protocol

from app.rooms.exceptions import InvalidSeatToken, RoomFull, RoomNotFound
from app.songs.schema import Era

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ"  # A to Z without I and O
CODE_LENGTH = 4
CODE_PATTERN = re.compile(f"[{CODE_ALPHABET}]{{{CODE_LENGTH}}}")
MAX_SEATS = 2


@dataclass
class Seat:
    index: int
    name: str
    token: str


@dataclass
class Room:
    code: str
    last_activity: float
    era: Era = Era.MIX
    seats: list[Seat] = field(default_factory=list)


class RoomListener(Protocol):
    async def room_filled(self, room: Room) -> None: ...

    def room_expired(self, code: str) -> None: ...


class RoomService:
    def __init__(
        self,
        rng: Random,
        clock: Callable[[], float],
        ttl_seconds: float,
        listeners: list[RoomListener] | None = None,
    ) -> None:
        self.rng = rng
        self.clock = clock
        self.ttl_seconds = ttl_seconds
        self.listeners: list[RoomListener] = listeners or []
        self.rooms: dict[str, Room] = {}

    def purge_expired(self) -> None:
        now = self.clock()
        for code in [
            c for c, room in self.rooms.items() if now - room.last_activity > self.ttl_seconds
        ]:
            del self.rooms[code]
            for listener in self.listeners:
                listener.room_expired(code)

    def new_code(self) -> str:
        while True:
            code = "".join(self.rng.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
            if code not in self.rooms:
                return code

    def add_seat(self, room: Room, name: str) -> Seat:
        seat = Seat(index=len(room.seats), name=name, token=secrets.token_urlsafe(24))
        room.seats.append(seat)
        return seat

    def create_room(self, name: str, era: Era = Era.MIX) -> tuple[Room, Seat]:
        self.purge_expired()
        room = Room(code=self.new_code(), last_activity=self.clock(), era=era)
        seat = self.add_seat(room, name)
        self.rooms[room.code] = room
        return room, seat

    def find_room(self, code: str) -> Room:
        self.purge_expired()
        normalized = code.upper()
        room = self.rooms.get(normalized) if CODE_PATTERN.fullmatch(normalized) else None
        if room is None:
            raise RoomNotFound
        return room

    async def join_room(self, code: str, name: str) -> tuple[Room, Seat]:
        room = self.find_room(code)
        if len(room.seats) >= MAX_SEATS:
            raise RoomFull
        seat = self.add_seat(room, name)
        self.touch(room)
        for listener in self.listeners:
            await listener.room_filled(room)
        return room, seat

    def authenticate(self, code: str, token: str) -> tuple[Room, Seat]:
        room = self.find_room(code)
        for seat in room.seats:
            if secrets.compare_digest(seat.token.encode(), token.encode()):
                return room, seat
        raise InvalidSeatToken

    def touch(self, room: Room) -> None:
        """Record an action. A room that already expired cannot be touched."""
        if self.rooms.get(room.code) is not room:
            raise RoomNotFound
        room.last_activity = self.clock()
