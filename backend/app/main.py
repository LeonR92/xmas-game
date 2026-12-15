"""Application factory. Random source and clock are injected for tests."""

import random
import time
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.db import build_engine, build_sessionmaker
from app.core.error_handlers import register_error_handlers
from app.core.settings import Settings
from app.game import routes as game_routes
from app.game.hub import Hub
from app.game.service_layer import GameService
from app.rooms import routes as room_routes
from app.rooms.service_layer import RoomService
from app.songs import routes as song_routes
from app.songs import service_layer as songs_service


def create_app(
    settings: Settings | None = None,
    *,
    rng: random.Random | None = None,
    clock: Callable[[], float] | None = None,
) -> FastAPI:
    settings = settings or Settings()
    rng = rng or random.Random()
    clock = clock or time.time
    engine = build_engine(settings.database_url)
    sessionmaker = build_sessionmaker(engine)
    hub = Hub()
    rooms = RoomService(rng, clock, settings.room_ttl_seconds)
    games = GameService(rooms, hub, sessionmaker, rng, cassettes_enabled=settings.cassettes_enabled)
    rooms.listeners.append(games)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        if settings.songs_seed_path is not None:
            async with sessionmaker() as session:
                await songs_service.load_seed(session, settings.songs_seed_path)
        yield
        await engine.dispose()

    app = FastAPI(title="Xmas 80s game", lifespan=lifespan)
    app.state.settings = settings
    app.state.sessionmaker = sessionmaker
    app.state.rooms = rooms
    app.state.games = games
    app.state.hub = hub
    register_error_handlers(app)
    app.include_router(room_routes.router)
    app.include_router(game_routes.router)
    app.include_router(song_routes.router)

    @app.get("/api/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
