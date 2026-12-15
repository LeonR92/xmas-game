"""Application settings, read from environment variables with the XMAS_ prefix."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="XMAS_", env_file=".env", extra="ignore")

    database_url: str = "sqlite+aiosqlite:///./data/xmas.db"
    songs_seed_path: Path | None = None
    cassettes_enabled: bool = True
    room_ttl_seconds: int = 24 * 60 * 60
    ws_hello_timeout_seconds: float = 10.0
