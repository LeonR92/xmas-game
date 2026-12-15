"""Live connections: one WebSocket for each seat."""

import contextlib
from typing import Any, Protocol

REPLACED_CLOSE_CODE = 4000


class Connection(Protocol):
    async def send_json(self, data: Any) -> None: ...

    async def close(self, code: int = 1000) -> None: ...


class Hub:
    def __init__(self) -> None:
        self.connections: dict[str, dict[int, Connection]] = {}

    async def register(self, code: str, seat: int, connection: Connection) -> None:
        """Make this the connection of the seat. A second tab replaces the first (G4)."""
        previous = self.connections.setdefault(code, {}).get(seat)
        self.connections[code][seat] = connection
        if previous is not None:
            with contextlib.suppress(Exception):
                await previous.close(REPLACED_CLOSE_CODE)

    def unregister(self, code: str, seat: int, connection: Connection) -> bool:
        """Drop the connection. Return True when it was the current one of the seat."""
        current = self.connections.get(code, {})
        if current.get(seat) is not connection:
            return False
        del current[seat]
        return True

    def is_connected(self, code: str, seat: int) -> bool:
        return seat in self.connections.get(code, {})

    def forget_room(self, code: str) -> None:
        self.connections.pop(code, None)

    async def send(self, code: str, seat: int, payload: Any) -> None:
        connection = self.connections.get(code, {}).get(seat)
        if connection is not None:
            with contextlib.suppress(Exception):
                await connection.send_json(payload)
