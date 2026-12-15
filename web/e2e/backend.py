"""Test launcher for the real backend. Adds a scripted first guesser and control routes under /test.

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
        self.first: int | None = None

    def choice(self, seq):  # type: ignore[no-untyped-def]
        if list(seq) == [0, 1] and self.first is not None:
            value, self.first = self.first, None
            return value
        return super().choice(seq)


rng = ScriptedRandom()
app = create_app(Settings(_env_file=None), rng=rng)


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


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("E2E_BACKEND_PORT", "8765")), log_level="warning")
