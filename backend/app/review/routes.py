from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.review import service_layer
from app.review.schema import ReviewPatch, ReviewSongItem, ReviewSongList
from app.review.service_layer import ReviewService
from app.songs import service_layer as songs_service
from app.songs.schema import SongStats


def get_review_service(request: Request) -> ReviewService:
    service: ReviewService = request.app.state.review
    return service


ReviewServiceDep = Annotated[ReviewService, Depends(get_review_service)]


def require_admin(
    request: Request,
    review: ReviewServiceDep,
    x_admin_passphrase: Annotated[str | None, Header()] = None,
) -> None:
    ip = request.client.host if request.client else "unknown"
    review.authorize(ip, x_admin_passphrase)


router = APIRouter(prefix="/api/review", tags=["review"], dependencies=[Depends(require_admin)])
SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get("/summary")
async def summary(session: SessionDep) -> SongStats:
    return await songs_service.build_stats(session)


@router.get("/songs")
async def list_songs(
    session: SessionDep,
    review: ReviewServiceDep,
    status: str = "",
    q: str = "",
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> ReviewSongList:
    return await service_layer.list_songs(
        session, review.pipeline, status=status, q=q, offset=offset, limit=limit
    )


@router.patch("/songs/{song_id}")
async def update_song(
    song_id: int, body: ReviewPatch, session: SessionDep, review: ReviewServiceDep
) -> ReviewSongItem:
    return await service_layer.update_song(
        session, review.pipeline, song_id, body.review_status, body.start_seconds
    )
