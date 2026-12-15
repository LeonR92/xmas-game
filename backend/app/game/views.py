"""Build the state payload of one seat. The guesser never gets the song before the reveal."""

from collections.abc import Callable

from app.game import rules
from app.game.schema import (
    DjSongView,
    PlayerView,
    ResultView,
    RevealSongView,
    StateView,
    YouView,
)
from app.game.state import GameState, Phase, SongInfo
from app.rooms.service_layer import Room

BOARD = rules.build_board()
DJ_SONG_PHASES = {Phase.BETTING, Phase.CLIP, Phase.REVEAL, Phase.GAME_OVER}
REVEAL_PHASES = {Phase.REVEAL, Phase.GAME_OVER}


def can_bet(game: GameState, seat: int) -> bool:
    return (
        game.cassettes_enabled
        and game.turn.phase is Phase.BETTING
        and not game.turn.bet
        and game.players[seat].cassettes >= 1
    )


def allowed_actions(game: GameState, seat: int) -> list[str]:
    turn = game.turn
    is_guesser = seat == turn.guesser
    match turn.phase:
        case Phase.ROLL:
            return ["roll"] if is_guesser else []
        case Phase.BLIZZARD_PICK:
            return [] if is_guesser else ["choose_category"]
        case Phase.BETTING:
            if is_guesser:
                return ["bet"] if can_bet(game, seat) else []
            return ["play"]
        case Phase.CLIP:
            if is_guesser:
                return []
            actions = ["judge", "next_song"]
            if turn.category is rules.Category.INTRO_SPRINT and turn.stage < rules.LAST_INTRO_STAGE:
                actions.append("next_stage")
            return actions
        case Phase.REVEAL | Phase.GIFT:
            return ["continue"]
        case Phase.GAME_OVER:
            return [] if seat in game.rematch else ["rematch"]
        case _:
            return []


def dj_song_view(song: SongInfo, category: str | None, stage: int) -> DjSongView:
    intro = category == rules.Category.INTRO_SPRINT
    return DjSongView(
        title=song.title,
        artist=song.artist,
        year=song.year,
        video_id=song.video_id,
        fallback_url=song.fallback_url,
        start_seconds=song.start_seconds,
        clip_start_seconds=0 if intro else song.start_seconds,
        clip_duration_seconds=rules.clip_seconds(category, stage) if category else 0,
    )


def song_view(game: GameState, seat: int) -> DjSongView | RevealSongView | None:
    turn = game.turn
    song = turn.song
    if song is None or turn.phase not in DJ_SONG_PHASES:
        return None
    if seat != turn.guesser:
        return dj_song_view(song, turn.category, turn.stage)
    if turn.phase in REVEAL_PHASES:
        return RevealSongView(title=song.title, artist=song.artist, year=song.year)
    return None


def build_view(
    room: Room,
    game: GameState | None,
    seat: int,
    is_connected: Callable[[int], bool],
    cassettes_enabled: bool,
) -> StateView:
    players = [
        PlayerView(
            seat=s.index,
            name=s.name,
            connected=is_connected(s.index),
            position=game.players[s.index].position if game else 0,
            square_category=BOARD[game.players[s.index].position] if game else BOARD[0],
            cassettes=game.players[s.index].cassettes if game else 0,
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
            category=None,
            square_category=None,
            last_roll=None,
            stage=None,
            bet=False,
            blizzard_options=None,
            gift_card=None,
            allowed_actions=[],
            judge_options=[],
            song=None,
            result=None,
            winner=None,
            rematch=[],
            notice=None,
            cassettes_enabled=cassettes_enabled,
        )
    turn = game.turn
    is_guesser = seat == turn.guesser
    is_judging = turn.phase is Phase.CLIP and not is_guesser and turn.category is not None
    result = turn.result
    return StateView(
        code=room.code,
        you=YouView(seat=seat, role="guesser" if is_guesser else "dj"),
        players=players,
        phase=turn.phase.value,
        turn=turn.number,
        guesser=turn.guesser,
        dj=1 - turn.guesser,
        category=turn.category.value if turn.category else None,
        square_category=turn.square_category,
        last_roll=turn.last_roll,
        stage=turn.stage if turn.category is rules.Category.INTRO_SPRINT else None,
        bet=turn.bet,
        blizzard_options=(
            [c.value for c in rules.BLIZZARD_OPTIONS]
            if turn.phase is Phase.BLIZZARD_PICK and not is_guesser
            else None
        ),
        gift_card=turn.card.value if turn.card else None,
        allowed_actions=allowed_actions(game, seat),
        judge_options=(
            list(rules.judge_options(turn.category, turn.stage))
            if is_judging and turn.category
            else []
        ),
        song=song_view(game, seat),
        result=(
            ResultView(
                result=result.result,
                steps=result.steps,
                start=result.start,
                end=result.end,
                cassette_lost=result.cassette_lost,
            )
            if result and turn.phase in REVEAL_PHASES
            else None
        ),
        winner=game.winner,
        rematch=sorted(game.rematch),
        notice=turn.notice,
        cassettes_enabled=game.cassettes_enabled,
    )
