import asyncio
from typing import Annotated, Any

from fastapi import APIRouter, Header, Request, WebSocket, WebSocketDisconnect

from app.core.error_handlers import error_body, websocket_close_code
from app.core.exceptions import DomainError
from app.core.settings import Settings
from app.game import rules
from app.game.exceptions import InvalidMessage
from app.game.schema import Ping, StateView, error_payload, parse_client_message, parse_hello
from app.game.service_layer import GameService
from app.rooms.exceptions import InvalidSeatToken, Unauthorized
from app.rooms.service_layer import RoomService

router = APIRouter(tags=["game"])


@router.get("/api/board")
async def board() -> dict[str, list[str]]:
    return {"squares": list(rules.build_board())}


@router.get("/api/rooms/{code}/state")
async def room_state(
    code: str,
    request: Request,
    x_seat_token: Annotated[str | None, Header()] = None,
) -> StateView:
    rooms: RoomService = request.app.state.rooms
    games: GameService = request.app.state.games
    if x_seat_token is None:
        rooms.find_room(code)
        raise InvalidSeatToken
    room, seat = rooms.authenticate(code, x_seat_token)
    return games.view_for(room, seat.index)


async def send_error(websocket: WebSocket, error: DomainError) -> None:
    body = error_body(error)
    await websocket.send_json(error_payload(body["code"], body["message"]))


@router.websocket("/ws/rooms/{code}")
async def room_socket(websocket: WebSocket, code: str) -> None:
    rooms: RoomService = websocket.app.state.rooms
    games: GameService = websocket.app.state.games
    settings: Settings = websocket.app.state.settings
    await websocket.accept()
    try:
        raw = await asyncio.wait_for(websocket.receive_json(), settings.ws_hello_timeout_seconds)
        room, seat = rooms.authenticate(code, parse_hello(raw).token)
    except DomainError as error:
        await send_error(websocket, error)
        await websocket.close(websocket_close_code(error))
        return
    except (TimeoutError, ValueError):
        await send_error(websocket, Unauthorized())
        await websocket.close(websocket_close_code(Unauthorized()))
        return
    except WebSocketDisconnect:
        return
    await games.connect(room, seat.index, websocket)
    try:
        while True:
            await handle_next_message(websocket, games, room, seat.index)
    except WebSocketDisconnect:
        pass
    finally:
        await games.disconnect(room, seat.index, websocket)


async def handle_next_message(
    websocket: WebSocket, games: GameService, room: Any, seat: int
) -> None:
    try:
        try:
            raw = await websocket.receive_json()
        except ValueError as error:
            raise InvalidMessage from error
        message = parse_client_message(raw)
        if isinstance(message, Ping):
            await websocket.send_json({"type": "pong"})
            return
        await games.handle(room, seat, message)
    except DomainError as error:
        await send_error(websocket, error)
