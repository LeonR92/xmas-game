from app.core.exceptions import InvalidInputError, NotFoundError


class SongNotFound(NotFoundError):
    code = "song_not_found"
    message = "Song not found"


class InvalidSongFile(InvalidInputError):
    code = "invalid_song_file"
    message = "The song file is not valid"
