"""A5: backend/.env.example lists every setting with a comment and a safe placeholder (T103)."""

from __future__ import annotations

import re
from pathlib import Path

from app.core.settings import Settings

EXAMPLE = Path(__file__).resolve().parents[1] / ".env.example"


def read_variables() -> dict[str, tuple[str, str]]:
    """Map each variable to (value, the comment line right above it)."""
    lines = EXAMPLE.read_text(encoding="utf-8").splitlines()
    found: dict[str, tuple[str, str]] = {}
    for index, line in enumerate(lines):
        match = re.match(r"^([A-Z][A-Z0-9_]*)=(.*)$", line)
        if match:
            found[match.group(1)] = (match.group(2), lines[index - 1] if index else "")
    return found


def test_the_example_lists_every_setting() -> None:
    expected = {f"XMAS_{name.upper()}" for name in Settings.model_fields}
    assert set(read_variables()) == expected


def test_every_variable_has_a_comment() -> None:
    for name, (_value, comment) in read_variables().items():
        assert comment.startswith("#"), f"{name} has no comment"


def test_the_example_holds_no_secret() -> None:
    variables = read_variables()
    assert variables["XMAS_ADMIN_PASSPHRASE"][0] in {"", "change-me"}
    text = EXAMPLE.read_text(encoding="utf-8")
    assert not re.search(r"AIza[0-9A-Za-z_-]{20,}", text)


def test_the_example_loads_as_settings(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """The placeholders are valid values, so a copy of the example starts the app."""
    (tmp_path / ".env").write_text(EXAMPLE.read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    settings = Settings()
    assert settings.review_max_wrong_tries > 0
    assert settings.room_ttl_seconds > 0
