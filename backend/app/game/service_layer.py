import asyncio
from collections.abc import Callable
from random import Random

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.game import rules
from app.game.exceptions import (
    GameNotStarted,
    InvalidResult,
    StaleTurn,
    WrongPhase,
    WrongRole,
)
from app.game.hub import Connection, Hub
from app.game.rules import Card, Category
from app.game.schema import (
    AnyClientMessage,
    Continue,
    GiveUp,
    Judge,
    Like,
    NextSong,
    Rematch,
    StateView,
)
from app.game.state import GameState, MoveResult, Phase, Player, SongInfo, Turn
from app.game.views import BOARD, build_view
from app.rooms.service_layer import Room, RoomService
from app.songs import service_layer as songs_service
from app.songs.models import ReviewStatus, Song
from app.songs.schema import Era

NO_SONGS_NOTICE = "no_songs"
SLEIGH_BOOST_STEPS = 2


def authorize(game: GameState, seat: int, turn: int | None, role: str, phases: set[Phase]) -> None:
    """Refuse an old turn, then a wrong role, then a wrong phase. Nothing changes on refusal."""
    if turn is not None and turn != game.turn.number:
        raise StaleTurn
    if role == "guesser" and seat != game.turn.guesser:
        raise WrongRole
    if role == "dj" and seat == game.turn.guesser:
        raise WrongRole
    if game.turn.phase not in phases:
        raise WrongPhase


def to_song_info(song: Song) -> SongInfo:
    return SongInfo(
        id=song.id,
        artist=song.artist,
        title=song.title,
        year=song.year,
        video_id=song.video_id,
        start_seconds=song.start_seconds,
        fallback_url=song.fallback_url,
    )


class GameService:
    def __init__(
        self,
        rooms: RoomService,
        hub: Hub,
        sessionmaker: async_sessionmaker[AsyncSession],
        rng: Random,
        clock: Callable[[], float],
    ) -> None:
        self.rooms = rooms
        self.hub = hub
        self.sessionmaker = sessionmaker
        self.rng = rng
        self.clock = clock
        self.games: dict[str, GameState] = {}
        self.locks: dict[str, asyncio.Lock] = {}

    # ---- room listener -------------------------------------------------------------------
    async def room_filled(self, room: Room) -> None:
        self.games[room.code] = await self.new_game(set(), room.era)
        await self.broadcast(room)

    def room_expired(self, code: str) -> None:
        self.games.pop(code, None)
        self.locks.pop(code, None)
        self.hub.forget_room(code)

    # ---- game set-up ---------------------------------------------------------------------
    async def new_game(self, used_song_ids: set[int], era: Era) -> GameState:
        guesser = self.rng.choice([0, 1])
        game = GameState(
            players=[Player(), Player()],
            deck=self.fresh_deck(),
            turn=Turn(number=1, guesser=guesser, square_category=BOARD[rules.START_SQUARE]),
            used_song_ids=used_song_ids,
            era=era,
        )
        await self.begin_turn(game, 1, guesser)
        return game

    def fresh_deck(self) -> list[Card]:
        deck = rules.build_deck()
        self.rng.shuffle(deck)
        return deck

    # ---- views and live connections --------------------------------------------------------
    def view_for(self, room: Room, seat: int) -> StateView:
        return build_view(
            room,
            self.games.get(room.code),
            seat,
            lambda other: self.hub.is_connected(room.code, other),
        )

    async def broadcast(self, room: Room) -> None:
        for seat in room.seats:
            await self.send_view(room, seat.index)

    async def send_view(self, room: Room, seat: int) -> None:
        payload = self.view_for(room, seat).model_dump(mode="json")
        await self.hub.send(room.code, seat, payload)

    async def connect(self, room: Room, seat: int, connection: Connection) -> None:
        self.rooms.touch(room)
        await self.hub.register(room.code, seat, connection)
        await self.broadcast(room)

    async def disconnect(self, room: Room, seat: int, connection: Connection) -> None:
        if self.hub.unregister(room.code, seat, connection):
            await self.broadcast(room)

    # ---- actions ---------------------------------------------------------------------------
    async def handle(self, room: Room, seat: int, message: AnyClientMessage) -> None:
        async with self.locks.setdefault(room.code, asyncio.Lock()):
            game = self.games.get(room.code)
            if game is None:
                raise GameNotStarted
            self.rooms.touch(room)
            await self.dispatch(room, game, seat, message)
            if isinstance(message, Like):
                await self.send_view(room, seat)  # the other player learns nothing about a like
            else:
                await self.broadcast(room)

    async def dispatch(
        self, room: Room, game: GameState, seat: int, message: AnyClientMessage
    ) -> None:
        match message:
            case Judge():
                self.judge(game, seat, message)
            case GiveUp():
                self.give_up(game, seat, message)
            case Like():
                self.like(game, seat, message)
            case NextSong():
                await self.next_song(game, seat, message)
            case Continue():
                await self.continue_turn(game, seat, message)
            case Rematch():
                await self.rematch(room, game, seat)

    def judge(self, game: GameState, seat: int, message: Judge) -> None:
        authorize(game, seat, message.turn, "dj", {Phase.CLIP})
        if message.result not in rules.JUDGE_OPTIONS:
            raise InvalidResult
        self.apply_result(game, message.result)

    def give_up(self, game: GameState, seat: int, message: GiveUp) -> None:
        authorize(game, seat, message.turn, "guesser", {Phase.CLIP})
        self.apply_result(game, rules.GAVE_UP)

    def like(self, game: GameState, seat: int, message: Like) -> None:
        """Set the wanted state, so a repeat is harmless."""
        authorize(game, seat, message.turn, "any", {Phase.REVEAL, Phase.GAME_OVER})
        song = game.turn.song
        if song is None:
            raise WrongPhase
        if message.liked:
            game.likes[seat][song.id] = song
        else:
            game.likes[seat].pop(song.id, None)

    def apply_result(self, game: GameState, result: str) -> None:
        """Move the guesser for the result of this song and end the clip."""
        turn = game.turn
        player = game.players[turn.guesser]
        outcome = rules.compute_move(turn.square_category, result, double_dip=player.double_dip)
        start = player.position
        if outcome.doubled:
            player.double_dip = False
        player.position = rules.move_position(start, outcome.steps)
        turn.result = MoveResult(
            result=result, steps=outcome.steps, start=start, end=player.position
        )
        if player.position == rules.TREE_SQUARE:
            self.win(game, turn.guesser)
        else:
            turn.phase = Phase.REVEAL

    async def next_song(self, game: GameState, seat: int, message: NextSong) -> None:
        authorize(game, seat, message.turn, "dj", {Phase.CLIP})
        turn = game.turn
        assert turn.song is not None
        async with self.sessionmaker() as session:
            await songs_service.set_review_status(session, turn.song.id, ReviewStatus.NEEDS_CHECK)
        christmas = turn.square_category == Category.CHRISTMAS_BONUS
        song = await self.draw_song(game, christmas=christmas)
        if song is None:
            await self.end_turn(game)
            return
        turn.song = song

    async def continue_turn(self, game: GameState, seat: int, message: Continue) -> None:
        authorize(game, seat, message.turn, "any", {Phase.REVEAL, Phase.GIFT})
        turn = game.turn
        if turn.phase is Phase.REVEAL and self.ended_on_gift_box(turn):
            self.play_card(game, self.draw_card(game))
            return
        await self.end_turn(game)

    async def rematch(self, room: Room, game: GameState, seat: int) -> None:
        authorize(game, seat, None, "any", {Phase.GAME_OVER})
        game.rematch.add(seat)
        if len(game.rematch) == len(room.seats):
            rematch = await self.new_game(set(game.used_song_ids), game.era)
            rematch.likes = game.likes
            self.games[room.code] = rematch

    # ---- helpers of the state machine -----------------------------------------------------
    def win(self, game: GameState, seat: int) -> None:
        game.turn.phase = Phase.GAME_OVER
        game.winner = seat
        game.rematch = set()

    def ended_on_gift_box(self, turn: Turn) -> bool:
        """Only an answer move that stops on a Gift box opens a card (A3). Passing does not."""
        return turn.result is not None and BOARD[turn.result.end] == Category.GIFT_BOX

    async def end_turn(self, game: GameState) -> None:
        guesser = game.turn.guesser
        if game.pending_skips > 0:
            game.pending_skips -= 1
        else:
            guesser = 1 - guesser
        await self.begin_turn(game, game.turn.number + 1, guesser)

    async def begin_turn(self, game: GameState, number: int, guesser: int) -> None:
        """Start a turn on the guesser's square: draw the song and go straight to the clip."""
        square = BOARD[game.players[guesser].position]
        turn = Turn(number=number, guesser=guesser, square_category=square)
        song = await self.draw_song(game, christmas=square == Category.CHRISTMAS_BONUS)
        if song is None:
            turn.phase = Phase.REVEAL
            turn.notice = NO_SONGS_NOTICE
        turn.song = song
        # Publish the turn only when it is complete. A connect can broadcast during the draw
        # without the room lock, and must not show a clip turn without a song.
        game.turn = turn

    async def draw_song(self, game: GameState, *, christmas: bool) -> SongInfo | None:
        """Pick an unused eligible song. Reset the used list once when none is left (G18).

        The draw time is saved, so that all rooms draw this song less often for a while.
        """
        now = self.clock()
        async with self.sessionmaker() as session:
            song = await songs_service.pick_song(
                session, self.rng, game.used_song_ids, now=now, christmas=christmas, era=game.era
            )
            if song is None and game.used_song_ids:
                game.used_song_ids.clear()
                song = await songs_service.pick_song(
                    session,
                    self.rng,
                    game.used_song_ids,
                    now=now,
                    christmas=christmas,
                    era=game.era,
                )
            if song is None:
                return None
            song.last_played_at = now
            await session.commit()
        game.used_song_ids.add(song.id)
        return to_song_info(song)

    def draw_card(self, game: GameState) -> Card:
        """Draw without replacement. Shuffle a full deck again when it is empty (G37)."""
        if not game.deck:
            game.deck = self.fresh_deck()
        return Card(game.deck.pop(0))

    def play_card(self, game: GameState, card: Card) -> None:
        turn = game.turn
        guesser = game.players[turn.guesser]
        turn.card = card
        turn.phase = Phase.GIFT
        match card:
            case Card.SLEIGH_BOOST:
                guesser.position = rules.move_position(guesser.position, SLEIGH_BOOST_STEPS)
            case Card.DOUBLE_DIP:
                guesser.double_dip = True
            case Card.ENCORE:
                game.pending_skips += 1
        if guesser.position == rules.TREE_SQUARE:
            self.win(game, turn.guesser)
