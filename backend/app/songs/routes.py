from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.songs import service_layer
from app.songs.schema import SongStats

router = APIRouter(prefix="/api/songs", tags=["songs"])


@router.get("/stats")
async def song_stats(session: Annotated[AsyncSession, Depends(get_session)]) -> SongStats:
    return await service_layer.build_stats(session)
