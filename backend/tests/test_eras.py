"""The room's music choice decides which release years are picked."""

import asyncio
import random
from collections import Counter

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.db import Base
from app.songs import service_layer as songs_service
from app.songs.models import ReviewStatus, Song
from app.songs.schema import Era


def song(title: str, year: int) -> Song:
    return Song(
        artist="A", title=title, year=year, tags=[], difficulty=1, video_id="v",
        start_seconds=0, fallback_url="", review_status=ReviewStatus.UNREVIEWED,
    )  # fmt: skip


def test_era_limits_years_and_mix_weighs_decades_equally(tmp_path):
    async def run():
        engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/eras.db")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        async with async_sessionmaker(engine)() as session:
            session.add_all([song(f"old{i}", 1985) for i in range(50)])
            session.add_all([song("nineties", 1995), song("noughties", 2009), song("new", 2010)])
            await session.commit()
            rng = random.Random(1)

            async def pick(era):
                found = await songs_service.pick_song(
                    session, rng, set(), now=0.0, christmas=False, era=era
                )
                return found.year

            assert await pick(Era.NINETIES) == 1995
            assert await pick(Era.NOUGHTIES) == 2009
            assert await pick(Era.MODERN) == 2010
            assert await pick(Era.EIGHTIES) == 1985
            counts = Counter([await pick(Era.MIX) for _ in range(400)])
        await engine.dispose()
        assert min(counts.values()) > 60

    asyncio.run(run())
