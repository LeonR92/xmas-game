"""Build the state payload of one seat. The guesser never gets the song before the reveal."""

from collections.abc import Callable

from app.game import rules
from app.game.schema import (
    DjSongView,
    LikedSongView,
    PlayerView,
    ResultView,
    RevealSongView,
    StateView,
    YouView,
)
from app.game.state import GameState, Phase, SongInfo
from app.rooms.service_layer import Room

BOARD = rules.build_board()
DJ_SONG_PHASES = {Phase.CLIP, Phase.REVEAL, Phase.GAME_OVER}
REVEAL_PHASES = {Phase.REVEAL, Phase.GAME_OVER}


def allowed_actions(game: GameState, seat: int) -> list[str]:
    turn = game.turn
    is_guesser = seat == turn.guesser
    like = ["like"] if turn.song else []
    match turn.phase:
        case Phase.CLIP:
            return ["give_up"] if is_guesser else ["judge", "next_song"]
        case Phase.REVEAL:
            return ["continue", *like]
        case Phase.GIFT:
            return ["continue"]
        case Phase.GAME_OVER:
            return [*([] if seat in game.rematch else ["rematch"]), *like]
        case _:
            return []


def dj_song_view(song: SongInfo) -> DjSongView:
    return DjSongView(
        title=song.title,
        artist=song.artist,
        year=song.year,
        video_id=song.video_id,
        fallback_url=song.fallback_url,
        start_seconds=song.start_seconds,
        clip_start_seconds=song.start_seconds,
        clip_duration_seconds=rules.NORMAL_CLIP_SECONDS,
    )


def song_view(game: GameState, seat: int) -> DjSongView | RevealSongView | None:
    turn = game.turn
    song = turn.song
    if song is None or turn.phase not in DJ_SONG_PHASES:
        return None
    if seat != turn.guesser:
        return dj_song_view(song)
    if turn.phase in REVEAL_PHASES:
        return RevealSongView(title=song.title, artist=song.artist, year=song.year)
    return None


def is_liked(game: GameState, seat: int) -> bool:
    """Only for a revealed song, so the state says nothing about a song that is hidden."""
    song = game.turn.song
    return song is not None and game.turn.phase in REVEAL_PHASES and song.id in game.likes[seat]


def liked_song_views(game: GameState, seat: int) -> list[LikedSongView]:
    """The own list of this seat. It holds only songs that were revealed before."""
    return [
        LikedSongView(title=s.title, artist=s.artist, year=s.year, url=s.fallback_url)
        for s in game.likes[seat].values()
    ]


def build_view(
    room: Room,
    game: GameState | None,
    seat: int,
    is_connected: Callable[[int], bool],
) -> StateView:
    players = [
        PlayerView(
            seat=s.index,
            name=s.name,
            connected=is_connected(s.index),
            position=game.players[s.index].position if game else 0,
            square_category=BOARD[game.players[s.index].position] if game else BOARD[0],
            double_dip=game.players[s.index].double_dip if game else False,
        )
        for s in room.seats
    ]
    if game is None:
        return StateView(
            code=room.code,
            you=YouView(seat=seat, role=None),
            players=players,
            phase=Phase.WAITING.value,
            turn=0,
            guesser=None,
            dj=None,
            square_category=None,
            gift_card=None,
            allowed_actions=[],
            judge_options=[],
            song=None,
            result=None,
            winner=None,
            rematch=[],
            notice=None,
            liked=False,
            liked_songs=[],
        )
    turn = game.turn
    is_guesser = seat == turn.guesser
    is_judging = turn.phase is Phase.CLIP and not is_guesser
    result = turn.result
    return StateView(
        code=room.code,
        you=YouView(seat=seat, role="guesser" if is_guesser else "dj"),
        players=players,
        phase=turn.phase.value,
        turn=turn.number,
        guesser=turn.guesser,
        dj=1 - turn.guesser,
        square_category=turn.square_category,
        gift_card=turn.card.value if turn.card else None,
        allowed_actions=allowed_actions(game, seat),
        judge_options=list(rules.JUDGE_OPTIONS) if is_judging else [],
        song=song_view(game, seat),
        result=(
            ResultView(
                result=result.result,
                steps=result.steps,
                start=result.start,
                end=result.end,
            )
            if result and turn.phase in REVEAL_PHASES
            else None
        ),
        winner=game.winner,
        rematch=sorted(game.rematch),
        notice=turn.notice,
        liked=is_liked(game, seat),
        liked_songs=liked_song_views(game, seat),
    )
