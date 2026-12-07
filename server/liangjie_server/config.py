"""Server settings. Override any of them with LIANGJIE_* environment variables."""

from functools import lru_cache
from pathlib import Path

from platformdirs import user_data_dir
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_data_dir() -> Path:
    # On Windows this is %LOCALAPPDATA%\LiangJie
    return Path(user_data_dir("LiangJie", appauthor=False))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LIANGJIE_")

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
    # Ollama, which runs the free local AI model on this PC.
    ollama_url: str = "http://127.0.0.1:11434"
    # Origins the desktop app's web view uses: Vite in development, Tauri on Windows.
    cors_origins: list[str] = [
        "http://localhost:1420",
        "http://tauri.localhost",
        "https://tauri.localhost",
        "tauri://localhost",
    ]

    def resolved_data_dir(self) -> Path:
        path = Path(self.data_dir) if self.data_dir else _default_data_dir()
        path.mkdir(parents=True, exist_ok=True)
        return path

    def resolved_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        return f"sqlite:///{(self.resolved_data_dir() / 'liangjie.db').as_posix()}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
