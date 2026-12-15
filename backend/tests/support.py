"""Test helpers: seeded random, fake clock and a two-device table harness."""

from __future__ import annotations

import asyncio
import contextlib
import copy
import json
import random
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine
from starlette.testclient import WebSocketTestSession

import app.songs.models as song_models
from app.core.db import Base
from app.songs import service_layer as songs_service

FIXTURE_SONGS: list[dict[str, Any]] = [
    {
        "artist": "Alpha Band",
        "title": "Zebra Dance Anthem",
        "year": 1983,
        "tags": [],
        "difficulty": 1,
        "video_id": "vidZEBRA01",
        "start_seconds": 42,
        "fallback_url": "https://music.example/watch?v=vidZEBRA01",
    },
    {
        "artist": "Bravo Crew",
        "title": "Quokka Night Fever",
        "year": 1984,
        "tags": ["one-hit-wonder", "early"],
        "difficulty": 2,
        "video_id": "vidQUOKKA2",
        "start_seconds": 30,
        "fallback_url": "https://music.example/watch?v=vidQUOKKA2",
    },
    {
        "artist": "Charlie Group",
        "title": "Walrus Moonlight",
        "year": 1985,
        "tags": ["mid"],
        "difficulty": 1,
        "video_id": "vidWALRUS3",
        "start_seconds": 12,
        "fallback_url": "https://music.example/watch?v=vidWALRUS3",
    },
    {
        "artist": "Delta Duo",
        "title": "Pangolin Heartbeat",
        "year": 1986,
        "tags": [],
        "difficulty": 3,
        "video_id": "vidPANGO04",
        "start_seconds": 55,
        "fallback_url": "https://music.example/watch?v=vidPANGO04",
    },
    {
        "artist": "Echo Five",
        "title": "Narwhal Skyline",
        "year": 1987,
        "tags": ["late"],
        "difficulty": 2,
        "video_id": "vidNARWH05",
        "start_seconds": 0,
        "fallback_url": "https://music.example/watch?v=vidNARWH05",
    },
    {
        "artist": "Foxtrot Trio",
        "title": "Ocelot Carnival",
        "year": 1988,
        "tags": [],
        "difficulty": 1,
        "video_id": "",
        "start_seconds": 8,
        "fallback_url": "https://music.example/search?q=ocelot-carnival",
    },
    {
        "artist": "Golf Choir",
        "title": "Santa Lemur Bells",
        "year": 1984,
        "tags": ["christmas"],
        "difficulty": 1,
        "video_id": "vidLEMUR07",
        "start_seconds": 20,
        "fallback_url": "https://music.example/watch?v=vidLEMUR07",
    },
    {
        "artist": "Hotel Chorus",
        "title": "Yeti Winter Wonder",
        "year": 1985,
        "tags": ["christmas", "mid"],
        "difficulty": 2,
        "video_id": "vidYETI008",
        "start_seconds": 25,
        "fallback_url": "https://music.example/watch?v=vidYETI008",
    },
]
CHRISTMAS_TITLES = {s["title"] for s in FIXTURE_SONGS if "christmas" in s["tags"]}
NORMAL_TITLES = {s["title"] for s in FIXTURE_SONGS if "christmas" not in s["tags"]}


def write_songs_file(path: Path, songs: list[dict[str, Any]] | None = None) -> Path:
    path.write_text(json.dumps(FIXTURE_SONGS if songs is None else songs), encoding="utf-8")
    return path


@dataclass
class FakeClock:
    now: float = 1_000_000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


async def create_schema(database_url: str) -> None:
    engine = create_async_engine(database_url)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    await engine.dispose()


def build_schema(database_url: str) -> None:
    asyncio.run(create_schema(database_url))


def walk(value: Any) -> Iterator[tuple[str | None, Any]]:
    """Yield (key, value) for every node of a JSON-like structure."""
    if isinstance(value, dict):
        for key, item in value.items():
            yield key, item
            yield from walk(item)
    elif isinstance(value, list):
        for item in value:
            yield None, item
            yield from walk(item)


SONG_KEYS = {"title", "artist", "year", "video_id", "fallback_url"}


def assert_no_song_data(view: dict[str, Any]) -> None:
    """Deep scan: no song key and no song value anywhere in a guesser payload."""
    blob = json.dumps(view)
    for song in FIXTURE_SONGS:
        for field in ("title", "artist", "video_id", "fallback_url"):
            if song[field]:
                assert song[field] not in blob, f"leaked {field}"
    keys = {key for key, _ in walk(view) if key}
    assert not (keys & SONG_KEYS), f"leaked keys {keys & SONG_KEYS}"
    assert view["song"] is None


class Table:
    """Two devices around one room, driven through the real HTTP and WebSocket routes."""

    def __init__(self, client: TestClient, app: FastAPI, rng: random.Random) -> None:
        self.client = client
        self.app = app
        self.rng = rng
        self.code = ""
        self.tokens: dict[int, str] = {}
        self.sockets: dict[int, WebSocketTestSession] = {}
        self.views: dict[int, dict[str, Any]] = {}
        self.closed = False

    # ---- white-box access (setup and snapshots only) -------------------------------
    @property
    def game(self) -> Any:
        return self.app.state.games.games[self.code]

    @property
    def room(self) -> Any:
        return self.app.state.rooms.rooms[self.code]

    def snapshot(self) -> Any:
        game = self.app.state.games.games.get(self.code)
        seats = [(s.name, s.token) for s in self.room.seats]
        return copy.deepcopy((game, seats))

    @property
    def guesser(self) -> int:
        return int(self.game.turn.guesser)

    @property
    def dj(self) -> int:
        return 1 - self.guesser

    def position(self, seat: int) -> int:
        return int(self.game.players[seat].position)

    # ---- room setup -------------------------------------------------------------------
    def open_room(self, name: str = "Anna") -> dict[str, Any]:
        response = self.client.post("/api/rooms", json={"name": name})
        assert response.status_code == 201, response.text
        body = response.json()
        self.code = body["code"]
        self.tokens[body["seat"]] = body["token"]
        return dict(body)

    def join_room(self, name: str = "Ben") -> dict[str, Any]:
        response = self.client.post(f"/api/rooms/{self.code}/join", json={"name": name})
        assert response.status_code == 200, response.text
        body = response.json()
        self.tokens[body["seat"]] = body["token"]
        for seat, socket in self.sockets.items():
            self.views[seat] = socket.receive_json()
        return dict(body)

    def connect(self, seat: int) -> dict[str, Any]:
        socket = self.client.websocket_connect(f"/ws/rooms/{self.code}").__enter__()
        socket.send_json({"type": "hello", "token": self.tokens[seat]})
        others = dict(self.sockets)
        self.sockets[seat] = socket
        message = socket.receive_json()
        assert message["type"] == "state", message
        self.views[seat] = message
        for other_seat, other in others.items():
            self.views[other_seat] = other.receive_json()
        return dict(message)

    def disconnect(self, seat: int) -> None:
        socket = self.sockets.pop(seat)
        socket.__exit__(None, None, None)
        for other_seat, other in self.sockets.items():
            self.views[other_seat] = other.receive_json()

    def start(self, names: tuple[str, str] = ("Anna", "Ben")) -> Table:
        """Create the room, connect host, join the second player, connect both."""
        self.open_room(names[0])
        self.connect(0)
        self.join_room(names[1])
        self.connect(1)
        return self

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        for socket in list(self.sockets.values()):
            with contextlib.suppress(Exception):
                socket.__exit__(None, None, None)
        self.sockets.clear()
        self.client.__exit__(None, None, None)

    # ---- actions -----------------------------------------------------------------------
    def send(self, seat: int, type: str, turn: int | None = None, **fields: Any) -> dict[str, Any]:
        """Send an action. Return the actor's reply: an error or the new state.

        A state reply is also read from every other connected socket.
        """
        message: dict[str, Any] = {"type": type, **fields}
        if turn is None and type != "rematch":
            turn = int(self.game.turn.number)
        if turn is not None:
            message["turn"] = turn
        self.sockets[seat].send_json(message)
        reply: dict[str, Any] = self.sockets[seat].receive_json()
        if reply["type"] == "state":
            self.views[seat] = reply
            for other_seat, other in self.sockets.items():
                if other_seat != seat:
                    self.views[other_seat] = other.receive_json()
        return reply

    def assert_quiet(self, seat: int) -> None:
        """Nothing is queued for this socket: a ping answers with the next message."""
        self.sockets[seat].send_json({"type": "ping"})
        assert self.sockets[seat].receive_json() == {"type": "pong"}

    def assert_refused(self, seat: int, type: str, code: str, **fields: Any) -> None:
        """Send an action that must be refused with `code`, with no state change."""
        before = self.snapshot()
        reply = self.send(seat, type, **fields)
        assert reply["type"] == "error", reply
        assert reply["code"] == code, reply
        assert self.snapshot() == before
        for connected in list(self.sockets):
            self.assert_quiet(connected)

    # ---- turn drivers -------------------------------------------------------------------
    def turn_at(self, position: int) -> dict[str, Any]:
        """Restart the current turn with the guesser standing on `position`.

        The turn starts again from that square: a new song is drawn and the phase is the clip.
        """
        game = self.game
        game.players[self.guesser].position = position
        games = self.app.state.games
        portal = self.client.portal
        assert portal is not None
        portal.call(games.begin_turn, game, game.turn.number, self.guesser)
        portal.call(games.broadcast, self.room)
        for seat, socket in self.sockets.items():
            self.views[seat] = socket.receive_json()
        return self.views[self.guesser]

    def judge(self, result: str) -> dict[str, Any]:
        return self.send(self.dj, "judge", result=result)

    def finish_turn(self) -> dict[str, Any]:
        return self.send(self.dj, "continue")

    def play_turn(self, result: str = "none", position: int | None = None) -> None:
        """Judge the current turn (optionally restarted on `position`) and continue."""
        if position is not None:
            self.turn_at(position)
        reply = self.judge(result)
        assert reply["type"] == "state", reply
        reply = self.finish_turn()
        assert reply["type"] == "state", reply

    def force_card(self, card: str) -> None:
        deck = self.game.deck
        if card in deck:
            deck.remove(card)
        deck.insert(0, card)

    def land_on_gift(self, card: str | None = None) -> dict[str, Any]:
        """Answer onto the Gift box on square 4 and continue past the reveal.

        Returns the state with the opened card. The guesser starts on square 3, a plain Song
        square, and "none" moves exactly 1 square, with or without Double dip.
        """
        if card is not None:
            self.force_card(card)
        self.turn_at(3)
        assert self.judge("none")["type"] == "state"
        assert self.game.turn.phase == "reveal"
        return self.finish_turn()

    def set_status(self, title: str, status: str) -> None:
        async def run() -> None:
            async with self.app.state.sessionmaker() as session:
                row = (
                    await session.execute(
                        select(song_models.Song).where(song_models.Song.title == title)
                    )
                ).scalar_one()
                await songs_service.set_review_status(
                    session, row.id, song_models.ReviewStatus(status)
                )

        self.client.portal.call(run)  # type: ignore[union-attr]
