from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.rooms.schema import CreateRoomRequest, NameRequest, SeatResponse
from app.rooms.service_layer import RoomService

router = APIRouter(prefix="/api/rooms", tags=["rooms"])


def get_room_service(request: Request) -> RoomService:
    service: RoomService = request.app.state.rooms
    return service


RoomServiceDep = Annotated[RoomService, Depends(get_room_service)]


@router.post("", status_code=201)
async def create_room(body: CreateRoomRequest, rooms: RoomServiceDep) -> SeatResponse:
    room, seat = rooms.create_room(body.name, body.era)
    return SeatResponse(code=room.code, seat=seat.index, name=seat.name, token=seat.token)


@router.post("/{code}/join")
async def join_room(code: str, body: NameRequest, rooms: RoomServiceDep) -> SeatResponse:
    room, seat = await rooms.join_room(code, body.name)
    return SeatResponse(code=room.code, seat=seat.index, name=seat.name, token=seat.token)
