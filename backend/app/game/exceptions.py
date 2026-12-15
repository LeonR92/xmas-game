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
    message = "This result is not possible for this category and stage"


class InvalidCategory(InvalidInputError):
    code = "invalid_category"
    message = "The DJ can select Artist, Title, Year or Intro sprint"


class InvalidBet(InvalidInputError):
    code = "invalid_bet"
    message = "A bet is exactly 1 cassette"


class AlreadyBet(ConflictError):
    code = "already_bet"
    message = "A cassette is already bet in this turn"


class NoCassettes(ConflictError):
    code = "no_cassettes"
    message = "You have no cassettes"


class CassettesDisabled(ConflictError):
    code = "cassettes_disabled"
    message = "Cassettes are switched off"


class NoMoreStages(ConflictError):
    code = "no_more_stages"
    message = "Intro sprint has 3 stages"
