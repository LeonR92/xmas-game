"""The game engine: turns, roles, die, categories, cassettes, gift cards, judging, rematch.

All rules live in rules.py. This module holds the state machine and talks to the song
database and to the live connections. It has no HTTP or WebSocket types.
"""

import asyncio
from random import Random

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.game import rules
from app.game.exceptions import (
    AlreadyBet,
    CassettesDisabled,
    GameNotStarted,
    InvalidBet,
    InvalidCategory,
    InvalidResult,
    NoCassettes,
    NoMoreStages,
    StaleTurn,
    WrongPhase,
    WrongRole,
)
from app.game.hub import Connection, Hub
from app.game.rules import Card, Category
from app.game.schema import (
    AnyClientMessage,
    Bet,
    ChooseCategory,
    Continue,
    Judge,
    NextSong,
    NextStage,
    Play,
    Rematch,
    Roll,
    StateView,
)
from app.game.state import GameState, MissedSong, MoveResult, Phase, Player, SongInfo, Turn
from app.game.views import BOARD, build_view
from app.rooms.service_layer import Room, RoomService
from app.songs import service_layer as songs_service
from app.songs.models import ReviewStatus, Song

NO_SONGS_NOTICE = "no_songs"
SLEIGH_BOOST_STEPS = 2
SLIPPERY_ICE_STEPS = 2
REWIND_STEPS = 1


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
        *,
        cassettes_enabled: bool,
    ) -> None:
        self.rooms = rooms
        self.hub = hub
        self.sessionmaker = sessionmaker
        self.rng = rng
        self.cassettes_enabled = cassettes_enabled
        self.games: dict[str, GameState] = {}
        self.locks: dict[str, asyncio.Lock] = {}

    # ---- room listener -------------------------------------------------------------------
    async def room_filled(self, room: Room) -> None:
        self.games[room.code] = self.new_game(set())
        await self.broadcast(room)

    def room_expired(self, code: str) -> None:
        self.games.pop(code, None)
        self.locks.pop(code, None)
        self.hub.forget_room(code)

    # ---- game set-up ---------------------------------------------------------------------
    def new_game(self, used_song_ids: set[int]) -> GameState:
        deck = self.fresh_deck()
        cassettes = rules.STARTING_CASSETTES if self.cassettes_enabled else 0
        return GameState(
            players=[Player(cassettes=cassettes), Player(cassettes=cassettes)],
            deck=deck,
            turn=Turn(number=1, guesser=self.rng.choice([0, 1])),
            cassettes_enabled=self.cassettes_enabled,
            used_song_ids=used_song_ids,
        )

    def fresh_deck(self) -> list[Card]:
        deck = rules.build_deck(cassettes_enabled=self.cassettes_enabled)
        self.rng.shuffle(deck)
        return deck

    # ---- views and live connections --------------------------------------------------------
    def view_for(self, room: Room, seat: int) -> StateView:
        return build_view(
            room,
            self.games.get(room.code),
            seat,
            lambda other: self.hub.is_connected(room.code, other),
            self.cassettes_enabled,
        )

    async def broadcast(self, room: Room) -> None:
        for seat in room.seats:
            payload = self.view_for(room, seat.index).model_dump(mode="json")
            await self.hub.send(room.code, seat.index, payload)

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
            await self.broadcast(room)

    async def dispatch(
        self, room: Room, game: GameState, seat: int, message: AnyClientMessage
    ) -> None:
        match message:
            case Roll():
                await self.roll(game, seat, message)
            case ChooseCategory():
                await self.choose_category(game, seat, message)
            case Bet():
                self.bet(game, seat, message)
            case Play():
                self.play(game, seat, message)
            case NextStage():
                self.next_stage(game, seat, message)
            case Judge():
                self.judge(game, seat, message)
            case NextSong():
                await self.next_song(game, seat, message)
            case Continue():
                self.continue_turn(game, seat, message)
            case Rematch():
                self.rematch(room, game, seat)

    async def roll(self, game: GameState, seat: int, message: Roll) -> None:
        authorize(game, seat, message.turn, "guesser", {Phase.ROLL})
        turn = game.turn
        turn.notice = None
        die = self.rng.randint(1, 6)
        player = game.players[seat]
        player.position = rules.move_position(player.position, die)
        turn.last_roll = die
        if player.position == rules.TREE_SQUARE:
            self.win(game, seat)
            return
        turn.square_category = BOARD[player.position]
        category = Category(turn.square_category)
        if category is Category.BLIZZARD:
            turn.phase = Phase.BLIZZARD_PICK
        elif category is Category.GIFT_BOX:
            self.play_card(game, self.draw_card(game))
        else:
            await self.begin_challenge(game, category)

    async def choose_category(self, game: GameState, seat: int, message: ChooseCategory) -> None:
        authorize(game, seat, message.turn, "dj", {Phase.BLIZZARD_PICK})
        try:
            category = Category(message.category)
        except ValueError as error:
            raise InvalidCategory from error
        if category not in rules.BLIZZARD_OPTIONS:
            raise InvalidCategory
        await self.begin_challenge(game, category)

    def bet(self, game: GameState, seat: int, message: Bet) -> None:
        authorize(game, seat, message.turn, "guesser", {Phase.BETTING})
        if not game.cassettes_enabled:
            raise CassettesDisabled
        if message.amount != 1:
            raise InvalidBet
        if game.turn.bet:
            raise AlreadyBet
        if game.players[seat].cassettes < 1:
            raise NoCassettes
        game.turn.bet = True

    def play(self, game: GameState, seat: int, message: Play) -> None:
        authorize(game, seat, message.turn, "dj", {Phase.BETTING})
        game.turn.phase = Phase.CLIP

    def next_stage(self, game: GameState, seat: int, message: NextStage) -> None:
        authorize(game, seat, message.turn, "dj", {Phase.CLIP})
        turn = game.turn
        if turn.category is not Category.INTRO_SPRINT:
            raise WrongPhase
        if turn.stage >= rules.LAST_INTRO_STAGE:
            raise NoMoreStages
        turn.stage += 1

    def judge(self, game: GameState, seat: int, message: Judge) -> None:
        authorize(game, seat, message.turn, "dj", {Phase.CLIP})
        turn = game.turn
        assert turn.category is not None
        if message.result not in rules.judge_options(turn.category, turn.stage):
            raise InvalidResult
        player = game.players[turn.guesser]
        outcome = rules.compute_move(
            turn.category, message.result, turn.stage, bet=turn.bet, double_dip=player.double_dip
        )
        start = player.position
        cassette_lost = False
        if outcome.correct:
            player.double_dip = False
            player.position = rules.move_position(start, outcome.steps)
        else:
            assert turn.song is not None
            player.last_missed = MissedSong(song=turn.song, category=turn.category)
            if turn.bet:
                player.cassettes = max(0, player.cassettes - 1)
                cassette_lost = True
        turn.result = MoveResult(
            result=message.result,
            steps=outcome.steps,
            start=start,
            end=player.position,
            cassette_lost=cassette_lost,
        )
        if player.position == rules.TREE_SQUARE:
            self.win(game, turn.guesser)
        else:
            turn.phase = Phase.REVEAL

    async def next_song(self, game: GameState, seat: int, message: NextSong) -> None:
        authorize(game, seat, message.turn, "dj", {Phase.CLIP})
        turn = game.turn
        assert turn.song is not None
        assert turn.category is not None
        async with self.sessionmaker() as session:
            await songs_service.set_review_status(session, turn.song.id, ReviewStatus.NEEDS_CHECK)
        song = await self.draw_song(game, turn.category)
        if song is None:
            self.end_turn(game, notice=NO_SONGS_NOTICE)
            return
        turn.song = song
        turn.stage = 1

    def continue_turn(self, game: GameState, seat: int, message: Continue) -> None:
        authorize(game, seat, message.turn, "any", {Phase.REVEAL, Phase.GIFT})
        turn = game.turn
        retry = turn.retry
        if turn.phase is Phase.GIFT and retry is not None:
            turn.retry = None
            turn.card = None
            turn.category = retry.category
            turn.song = retry.song
            turn.stage = 1
            turn.bet = False
            turn.phase = Phase.BETTING
            return
        self.end_turn(game)

    def rematch(self, room: Room, game: GameState, seat: int) -> None:
        authorize(game, seat, None, "any", {Phase.GAME_OVER})
        game.rematch.add(seat)
        if len(game.rematch) == len(room.seats):
            self.games[room.code] = self.new_game(set(game.used_song_ids))

    # ---- helpers of the state machine -----------------------------------------------------
    def win(self, game: GameState, seat: int) -> None:
        game.turn.phase = Phase.GAME_OVER
        game.winner = seat
        game.rematch = set()

    def end_turn(self, game: GameState, notice: str | None = None) -> None:
        guesser = game.turn.guesser
        if game.pending_skips > 0:
            game.pending_skips -= 1
        else:
            guesser = 1 - guesser
        game.turn = Turn(number=game.turn.number + 1, guesser=guesser, notice=notice)

    async def begin_challenge(self, game: GameState, category: Category) -> None:
        song = await self.draw_song(game, category)
        if song is None:
            self.end_turn(game, notice=NO_SONGS_NOTICE)
            return
        turn = game.turn
        turn.category = category
        turn.song = song
        turn.stage = 1
        turn.bet = False
        turn.phase = Phase.BETTING

    async def draw_song(self, game: GameState, category: Category) -> SongInfo | None:
        """Pick an unused eligible song. Reset the used list once when none is left (G18)."""
        christmas = category is Category.CHRISTMAS_BONUS
        async with self.sessionmaker() as session:
            song = await songs_service.pick_song(
                session, self.rng, game.used_song_ids, christmas=christmas
            )
            if song is None and game.used_song_ids:
                game.used_song_ids.clear()
                song = await songs_service.pick_song(
                    session, self.rng, game.used_song_ids, christmas=christmas
                )
        if song is None:
            return None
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
        other = game.players[1 - turn.guesser]
        turn.card = card
        turn.phase = Phase.GIFT
        match card:
            case Card.SLEIGH_BOOST:
                guesser.position = rules.move_position(guesser.position, SLEIGH_BOOST_STEPS)
            case Card.SLIPPERY_ICE:
                guesser.position = rules.move_position(guesser.position, -SLIPPERY_ICE_STEPS)
            case Card.SWAP_SEATS:
                guesser.position, other.position = other.position, guesser.position
            case Card.MIXTAPE_THIEF:
                if other.cassettes > 0:
                    other.cassettes -= 1
                    guesser.cassettes += 1
            case Card.SNOWED_IN:
                game.pending_skips += 1
            case Card.DOUBLE_DIP:
                guesser.double_dip = True
            case Card.REWIND:
                if guesser.last_missed is not None:
                    turn.retry = guesser.last_missed
                else:
                    guesser.position = rules.move_position(guesser.position, REWIND_STEPS)
        if guesser.position == rules.TREE_SQUARE:
            self.win(game, turn.guesser)
