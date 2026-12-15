"""D29 and A5: no cassette setting, and the settings read backend/.env (T81, T105)."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.core.settings import Settings


def test_there_is_no_cassettes_setting(monkeypatch: pytest.MonkeyPatch) -> None:
    """T81: the field is gone and a leftover value is ignored (G13)."""
    assert "cassettes_enabled" not in Settings.model_fields
    monkeypatch.setenv("XMAS_CASSETTES_ENABLED", "true")
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert not hasattr(settings, "cassettes_enabled")


def test_a_leftover_cassettes_line_in_the_env_file_is_ignored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """T81"""
    (tmp_path / ".env").write_text("XMAS_CASSETTES_ENABLED=false\nXMAS_ROOM_TTL_SECONDS=77\n")
    monkeypatch.chdir(tmp_path)
    settings = Settings()
    assert settings.room_ttl_seconds == 77


def test_a_value_in_the_env_file_is_used(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """T105"""
    (tmp_path / ".env").write_text("XMAS_ROOM_TTL_SECONDS=123\nXMAS_ADMIN_PASSPHRASE=from-file\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("XMAS_ROOM_TTL_SECONDS", raising=False)
    monkeypatch.delenv("XMAS_ADMIN_PASSPHRASE", raising=False)
    settings = Settings()
    assert settings.room_ttl_seconds == 123
    assert settings.admin_passphrase == "from-file"


def test_a_real_environment_variable_wins_over_the_env_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """T105, G14"""
    (tmp_path / ".env").write_text("XMAS_ROOM_TTL_SECONDS=123\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("XMAS_ROOM_TTL_SECONDS", "456")
    assert Settings().room_ttl_seconds == 456
