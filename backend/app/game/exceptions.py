from app.core.exceptions import ConflictError, ForbiddenError, InvalidInputError


class InvalidMessage(InvalidInputError):
    code = "invalid_message"
    message = "The message is not valid"


class GameNotStarted(ConflictError):
    code = "game_not_started"
    message = "The game starts when the second player joins"


class StaleTurn(ConflictError):
    code = "stale_turn"
    message = "This action is for an old turn"


class WrongRole(ForbiddenError):
    code = "wrong_role"
    message = "This action is not for your role"


class WrongPhase(ConflictError):
    code = "wrong_phase"
    message = "This action is not possible now"


class InvalidResult(InvalidInputError):
    code = "invalid_result"
    message = "The result is both, one or none"
