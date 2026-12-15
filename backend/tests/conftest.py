from __future__ import annotations

import itertools
import random
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.settings import Settings
from app.main import create_app
from tests.support import FakeClock, Table, build_schema, write_songs_file

TableFactory = Callable[..., Table]


@pytest.fixture
def songs_file(tmp_path: Path) -> Path:
    return write_songs_file(tmp_path / "songs.json")


@pytest.fixture
def make_table(tmp_path: Path, songs_file: Path) -> Iterator[TableFactory]:
    created: list[Table] = []
    counter = itertools.count()

    def factory(
        *,
        seed: int = 0,
        clock: FakeClock | None = None,
        db_name: str | None = None,
        seed_path: Path | None = None,
        admin_passphrase: str | None = None,
        state_path: Path | None = None,
    ) -> Table:
        name = db_name or f"game{next(counter)}.db"
        database_url = f"sqlite+aiosqlite:///{tmp_path / name}"
        build_schema(database_url)
        settings = Settings(
            database_url=database_url,
            songs_seed_path=seed_path or songs_file,
            admin_passphrase=admin_passphrase,
            pipeline_state_path=state_path,
            _env_file=None,  # type: ignore[call-arg]
        )
        rng = random.Random(seed)
        app = create_app(settings, rng=rng, clock=clock or FakeClock())
        client = TestClient(app)
        client.__enter__()
        table = Table(client, app, rng)
        created.append(table)
        return table

    yield factory
    for table in reversed(created):
        table.close()


@pytest.fixture
def table(make_table: TableFactory) -> Table:
    """A started game: two players connected, first turn in the clip phase."""
    return make_table(seed=1).start()
