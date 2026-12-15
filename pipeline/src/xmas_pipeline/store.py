"""Read and write songs.json and pipeline-state.json (the I/O edge)."""

import json
import os
from pathlib import Path
from typing import Any

Songs = list[dict[str, Any]]
State = dict[str, dict[str, Any]]


def write_json_atomically(path: Path, payload: Any) -> None:
    temp_path = path.with_name(path.name + ".tmp")
    temp_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temp_path, path)


def load_songs(path: Path) -> Songs:
    loaded = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, list):
        raise ValueError(f"{path} must contain a JSON array")
    return loaded


def save_songs(path: Path, songs: Songs) -> None:
    write_json_atomically(path, songs)


def load_state(path: Path) -> State:
    if not path.exists():
        return {}
    loaded = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return loaded


def save_state(path: Path, state: State) -> None:
    write_json_atomically(path, state)
