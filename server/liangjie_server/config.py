"""Server settings. Override any of them with LIANGJIE_* environment variables."""

from functools import lru_cache
from pathlib import Path

from platformdirs import user_data_dir
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_database_url() -> str:
    # On Windows this is %LOCALAPPDATA%\LiangJie\liangjie.db
    data_dir = Path(user_data_dir("LiangJie", appauthor=False))
    data_dir.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{(data_dir / 'liangjie.db').as_posix()}"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LIANGJIE_")

    host: str = "127.0.0.1"
    port: int = 8765
    database_url: str = ""
    # Origins the desktop app's web view uses: Vite in development, Tauri on Windows.
    cors_origins: list[str] = [
        "http://localhost:1420",
        "http://tauri.localhost",
        "https://tauri.localhost",
        "tauri://localhost",
    ]

    def resolved_database_url(self) -> str:
        return self.database_url or _default_database_url()


@lru_cache
def get_settings() -> Settings:
    return Settings()
