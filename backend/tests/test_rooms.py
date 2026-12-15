"""R1, R2 (T1, T3, T4, T5, T9), room expiry and reconnect."""

from __future__ import annotations

import re
from collections.abc import Mapping

import pytest
from starlette.websockets import WebSocketDisconnect

from tests.conftest import TableFactory
from tests.support import FakeClock, Table, assert_no_song_data

CODE_PATTERN = r"[A-HJ-NP-Z]{4}"


def test_create_room_returns_code_seat_and_token(make_table: TableFactory) -> None:
    table = make_table()
    body = table.open_room("  Anna ")
    assert re.fullmatch(CODE_PATTERN, body["code"])
    assert body["seat"] == 0
    assert body["name"] == "Anna"
    assert body["token"]


@pytest.mark.parametrize("name", ["", "   ", "x" * 21])
def test_name_must_have_1_to_20_characters_after_trim(make_table: TableFactory, name: str) -> None:
    table = make_table()
    assert table.client.post("/api/rooms", json={"name": name}).status_code == 422
    assert table.app.state.rooms.rooms == {}


def test_same_name_is_allowed_for_both_players(make_table: TableFactory) -> None:
    table = make_table().start(("Sam", "Sam"))
    assert [p["name"] for p in table.views[0]["players"]] == ["Sam", "Sam"]


def test_room_code_collision_gets_a_new_code(make_table: TableFactory) -> None:
    table = make_table(seed=5)
    first = table.client.post("/api/rooms", json={"name": "A"}).json()["code"]
    table.rng.seed(5)  # the next draw collides with the first code
    second = table.client.post("/api/rooms", json={"name": "B"}).json()["code"]
    assert second != first
    assert re.fullmatch(CODE_PATTERN, second)
    assert len(table.app.state.rooms.rooms) == 2


def test_both_sockets_get_both_names_after_join(make_table: TableFactory) -> None:
    table = make_table()
    table.open_room("Anna")
    first = table.connect(0)
    assert first["phase"] == "waiting"
    assert [p["name"] for p in first["players"]] == ["Anna"]
    body = table.join_room("Ben")
    assert body["seat"] == 1
    assert [p["name"] for p in table.views[0]["players"]] == ["Anna", "Ben"]
    second = table.connect(1)
    assert [p["name"] for p in second["players"]] == ["Anna", "Ben"]
    assert table.views[0]["players"][1]["connected"] is True
    assert second["phase"] == "roll"
    assert second["you"]["seat"] == 1


def test_join_is_case_insensitive(make_table: TableFactory) -> None:
    table = make_table()
    table.open_room()
    response = table.client.post(f"/api/rooms/{table.code.lower()}/join", json={"name": "Ben"})
    assert response.status_code == 200


def test_third_device_is_refused_and_nothing_changes(make_table: TableFactory) -> None:
    table = make_table().start()
    before = table.snapshot()
    response = table.client.post(f"/api/rooms/{table.code}/join", json={"name": "Eve"})
    assert response.status_code == 409
    assert response.json()["error"] == {"code": "room_full", "message": "Room is full"}
    assert table.snapshot() == before
    table.assert_quiet(0)
    table.assert_quiet(1)


@pytest.mark.parametrize("code", ["ZZZZ", "ABC", "ABCDE", "AB1D", "IIII", "OOOO", "AB-D", "ab d"])
def test_unknown_or_malformed_code_is_room_not_found(make_table: TableFactory, code: str) -> None:
    table = make_table()
    table.open_room()
    response = table.client.post(f"/api/rooms/{code}/join", json={"name": "Ben"})
    assert response.status_code == 404
    assert response.json()["error"] == {"code": "room_not_found", "message": "Room not found"}


def test_websocket_for_unknown_room_is_refused(make_table: TableFactory) -> None:
    table = make_table()
    with table.client.websocket_connect("/ws/rooms/ZZZZ") as socket:
        socket.send_json({"type": "hello", "token": "whatever"})
        assert socket.receive_json()["code"] == "room_not_found"
        with pytest.raises(WebSocketDisconnect) as closed:
            socket.receive_json()
        assert closed.value.code == 4404


def refused_socket(table: Table, code: str, first_message: Mapping[str, object]) -> int:
    with table.client.websocket_connect(f"/ws/rooms/{code}") as socket:
        socket.send_json(first_message)
        reply = socket.receive_json()
        assert reply["type"] == "error"
        with pytest.raises(WebSocketDisconnect) as closed:
            socket.receive_json()
        return int(closed.value.code)


def test_actions_without_a_valid_seat_are_refused(make_table: TableFactory) -> None:
    table = make_table(seed=1).start()
    other = make_table(seed=2).start()
    before = table.snapshot()
    other_before = other.snapshot()
    # no hello: an action as the first message
    assert refused_socket(table, table.code, {"type": "roll", "turn": 1}) == 4401
    # a token from a different room
    foreign = {"type": "hello", "token": other.tokens[0]}
    assert refused_socket(table, table.code, foreign) == 4401
    # a forged token
    assert refused_socket(table, table.code, {"type": "hello", "token": "forged"}) == 4401
    assert table.snapshot() == before
    assert other.snapshot() == other_before
    table.assert_quiet(0)
    table.assert_quiet(1)


def test_state_over_http_needs_the_seat_token(make_table: TableFactory) -> None:
    table = make_table().start()
    url = f"/api/rooms/{table.code}/state"
    assert table.client.get(url).status_code == 403
    assert table.client.get(url, headers={"X-Seat-Token": "forged"}).status_code == 403
    ok = table.client.get(url, headers={"X-Seat-Token": table.tokens[0]})
    assert ok.status_code == 200
    assert ok.json()["you"]["seat"] == 0
    assert table.client.get("/api/rooms/ZZZZ/state").status_code == 404


def test_room_expires_24_hours_after_its_last_action(make_table: TableFactory) -> None:
    clock = FakeClock()
    table = make_table(clock=clock)
    table.open_room()
    clock.advance(24 * 3600 + 1)
    response = table.client.post(f"/api/rooms/{table.code}/join", json={"name": "Ben"})
    assert response.status_code == 404
    assert table.app.state.rooms.rooms == {}


def test_activity_keeps_a_room_alive(make_table: TableFactory) -> None:
    clock = FakeClock()
    table = make_table(clock=clock)
    table.open_room()
    clock.advance(23 * 3600)
    table.connect(0)  # activity
    clock.advance(23 * 3600)
    response = table.client.post(f"/api/rooms/{table.code}/join", json={"name": "Ben"})
    assert response.status_code == 200


def test_expired_room_drops_its_game(make_table: TableFactory) -> None:
    clock = FakeClock()
    table = make_table(clock=clock).start()
    code = table.code
    clock.advance(24 * 3600 + 1)
    assert table.client.get(f"/api/rooms/{code}/state").status_code == 404
    assert code not in table.app.state.games.games


def test_reconnect_returns_to_same_seat_and_state(make_table: TableFactory) -> None:
    table = make_table(seed=1).start()
    table.start_challenge("year")
    guesser, dj = table.guesser, table.dj
    table.send(guesser, "bet")
    before = table.views[guesser]
    table.disconnect(guesser)
    assert table.views[dj]["players"][guesser]["connected"] is False
    again = table.connect(guesser)
    assert table.views[dj]["players"][guesser]["connected"] is True
    for key in ("you", "phase", "turn", "category", "stage", "bet", "players"):
        if key == "players":
            assert [p["position"] for p in again[key]] == [p["position"] for p in before[key]]
            assert [p["cassettes"] for p in again[key]] == [p["cassettes"] for p in before[key]]
        else:
            assert again[key] == before[key]
    assert_no_song_data(again)


def test_second_tab_with_same_token_replaces_the_first(make_table: TableFactory) -> None:
    table = make_table().start()
    first = table.sockets[1]
    table.sockets[1] = table.client.websocket_connect(f"/ws/rooms/{table.code}").__enter__()
    table.sockets[1].send_json({"type": "hello", "token": table.tokens[1]})
    assert table.sockets[1].receive_json()["type"] == "state"
    table.views[0] = table.sockets[0].receive_json()
    with pytest.raises(WebSocketDisconnect) as closed:
        first.receive_json()
    assert closed.value.code == 4000
    first.__exit__(None, None, None)  # the browser would close its side
    assert table.views[0]["players"][1]["connected"] is True
    table.assert_quiet(0)
