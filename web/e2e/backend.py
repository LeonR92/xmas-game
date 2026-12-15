"""Test launcher for the real backend. Adds a scripted die and a few control routes under /test.

It imports the backend app unchanged. The control routes exist only here, never in backend/app.
Run from the backend folder: PYTHONPATH=. uv run python ../web/e2e/backend.py
"""

import os
import random

import uvicorn
from fastapi import Request

from app.core.settings import Settings
from app.game.rules import Card
from app.main import create_app


class ScriptedRandom(random.Random):
    def __init__(self) -> None:
        super().__init__()
        self.dice: list[int] = []
        self.first: int | None = None

    def randint(self, a: int, b: int) -> int:
        if (a, b) == (1, 6) and self.dice:
            return self.dice.pop(0)
        return super().randint(a, b)

    def choice(self, seq):  # type: ignore[no-untyped-def]
        if list(seq) == [0, 1] and self.first is not None:
            value, self.first = self.first, None
            return value
        return super().choice(seq)


rng = ScriptedRandom()
app = create_app(Settings(), rng=rng)


@app.post("/test/dice")
async def set_dice(request: Request) -> dict[str, list[int]]:
    rng.dice = [int(v) for v in (await request.json())["values"]]
    return {"dice": rng.dice}


@app.post("/test/first")
async def set_first(request: Request) -> dict[str, int]:
    rng.first = int((await request.json())["seat"])
    return {"first": rng.first}


@app.post("/test/position")
async def set_position(request: Request) -> dict[str, int]:
    body = await request.json()
    game = request.app.state.games.games[body["code"]]
    game.players[int(body["seat"])].position = int(body["position"])
    return {"position": int(body["position"])}


@app.post("/test/card")
async def set_card(request: Request) -> dict[str, str]:
    body = await request.json()
    game = request.app.state.games.games[body["code"]]
    card = Card(body["card"])
    if card in game.deck:
        game.deck.remove(card)
    game.deck.insert(0, card)
    return {"card": card.value}


@app.post("/test/cassettes")
async def set_cassettes(request: Request) -> dict[str, int]:
    body = await request.json()
    game = request.app.state.games.games[body["code"]]
    game.players[int(body["seat"])].cassettes = int(body["count"])
    return {"count": int(body["count"])}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("E2E_BACKEND_PORT", "8765")), log_level="warning")
