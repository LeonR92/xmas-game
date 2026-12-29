"""Application factory. Random source and clock are injected for tests."""

import logging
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
from app.review import routes as review_routes
from app.review.service_layer import RateLimiter, ReviewService
from app.rooms import routes as room_routes
from app.rooms.service_layer import RoomService
from app.songs import routes as song_routes
from app.songs import service_layer as songs_service
from app.songs.pipeline_state import PipelineStateReader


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
    review = ReviewService(
        settings.admin_passphrase,
        RateLimiter(clock, settings.review_max_wrong_tries, settings.review_window_seconds),
        PipelineStateReader(settings.pipeline_state_path),
    )
    rooms = RoomService(rng, clock, settings.room_ttl_seconds)
    games = GameService(rooms, hub, sessionmaker, rng, clock)
    rooms.listeners.append(games)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        if settings.songs_seed_path is not None:
            async with sessionmaker() as session:
                report = await songs_service.sync_songs(
                    session, settings.songs_seed_path, settings.pipeline_state_path
                )
            for warning in report.warnings:
                logging.getLogger("app.songs").warning(warning)
        yield
        await engine.dispose()

    app = FastAPI(title="Xmas 80s game", lifespan=lifespan)
    app.state.settings = settings
    app.state.sessionmaker = sessionmaker
    app.state.rooms = rooms
    app.state.games = games
    app.state.hub = hub
    app.state.review = review
    register_error_handlers(app)
    app.include_router(room_routes.router)
    app.include_router(game_routes.router)
    app.include_router(song_routes.router)
    app.include_router(review_routes.router)

    @app.get("/api/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
