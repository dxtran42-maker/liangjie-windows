"""Server settings. Override any of them with LIANGJIE_* environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from platformdirs import user_data_dir
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_data_dir() -> Path:
    # On Windows this is %LOCALAPPDATA%\LiangJie
    return Path(user_data_dir("LiangJie", appauthor=False))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LIANGJIE_")

    # local: the server on Viet's PC (SQLite, Windows Credential Manager, backups).
    # cloud: the shared copy the phone app and the PC sync with (Postgres, secrets from
    # the host's settings, sign-up closed). See docs/cloud.md.
    mode: Literal["local", "cloud"] = "local"
    host: str = "127.0.0.1"
    port: int = 8765
    database_url: str = ""
    # Folder for the database, the sign-in key and backups. Empty means the default above.
    data_dir: str = ""
    # How long a sign-in lasts before the app asks for the password again.
    token_days: int = 30
    # Load the bundled course content into the database at start-up.
    import_content: bool = True
    # Copy the database to <data folder>/backups once a day at start-up.
    auto_backup: bool = True
    # Where secrets such as the Gemini key live: keyring (Windows Credential Manager), file or memory.
    secret_store: str = "keyring"
    # Ollama, which runs the free local AI model on this PC (never used in the cloud).
    ollama_url: str = "http://127.0.0.1:11434"
    # PC only: sync with the cloud server in the background once Cloud sync is connected.
    background_sync: bool = True
    # Cloud only: the folder with the built phone app (index.html, assets, service worker),
    # served from the server's own address. Empty: the server's packaged copy, if there is one.
    web_dir: str = ""
    # Cloud only: the sign-in signing key, from the host's secret settings (never a file there).
    jwt_secret: str = ""
    # Cloud only: the Gemini key, from the host's secret settings. It never leaves the server.
    gemini_api_key: str = ""
    # Cloud only: creating the one account needs this code, and only while no account exists.
    # Empty means nobody can create an account.
    setup_code: str = ""
    # Cloud only: a ceiling on AI requests a day, whatever the daily limit in Settings says.
    ai_daily_cap: int = 150
    # Wrong passwords allowed in a row before sign-in pauses, and for how long.
    login_attempts: int = 5
    login_lock_minutes: int = 15
    # Origins allowed to call the server: Vite in development and Tauri on Windows. In the
    # cloud the phone app is served from the server's own address, so it needs no entry.
    cors_origins: list[str] = [
        "http://localhost:1420",
        "http://tauri.localhost",
        "https://tauri.localhost",
        "tauri://localhost",
    ]

    @property
    def cloud(self) -> bool:
        return self.mode == "cloud"

    def resolved_data_dir(self) -> Path:
        if self.data_dir:
            path = Path(self.data_dir)
        elif self.cloud:
            # Cloud hosts give the app a throwaway disk: only caches go here.
            path = Path("/tmp/liangjie")
        else:
            path = _default_data_dir()
        path.mkdir(parents=True, exist_ok=True)
        return path

    def resolved_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        if self.cloud:
            raise RuntimeError("Cloud mode needs LIANGJIE_DATABASE_URL (the Postgres address).")
        return f"sqlite:///{(self.resolved_data_dir() / 'liangjie.db').as_posix()}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
