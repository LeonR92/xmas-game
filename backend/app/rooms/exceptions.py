from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError


class RoomNotFound(NotFoundError):
    code = "room_not_found"
    message = "Room not found"


class RoomFull(ConflictError):
    code = "room_full"
    message = "Room is full"


class InvalidSeatToken(ForbiddenError):
    code = "invalid_token"
    message = "This device has no seat in the room"


class Unauthorized(ForbiddenError):
    code = "unauthorized"
    message = "Send a hello message with your seat token first"
