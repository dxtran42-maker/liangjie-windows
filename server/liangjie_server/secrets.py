"""Where the server keeps secrets such as the Gemini API key.

On Windows the key goes into Windows Credential Manager (through the keyring
library), so it never sits in a plain file or the database. Elsewhere, if no
system keyring exists, it falls back to a file readable only by the user.
Tests use the in-memory store.
"""

import logging
import os
from pathlib import Path
from typing import Protocol

SERVICE = "LiangJie"
log = logging.getLogger(__name__)


class SecretStore(Protocol):
    def get(self, name: str) -> str | None: ...
    def set(self, name: str, value: str) -> None: ...
    def delete(self, name: str) -> None: ...


class MemoryStore:
    def __init__(self) -> None:
        self._values: dict[str, str] = {}

    def get(self, name: str) -> str | None:
        return self._values.get(name)

    def set(self, name: str, value: str) -> None:
        self._values[name] = value

    def delete(self, name: str) -> None:
        self._values.pop(name, None)


class FileStore:
    """Fallback for machines without a keyring: one file per secret, owner-only."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder / "secrets"

    def _path(self, name: str) -> Path:
        return self.folder / f"{name}.txt"

    def get(self, name: str) -> str | None:
        path = self._path(name)
        if not path.exists():
            return None
        return path.read_text(encoding="utf-8").strip() or None

    def set(self, name: str, value: str) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        path = self._path(name)
        path.write_text(value, encoding="utf-8")
        os.chmod(path, 0o600)

    def delete(self, name: str) -> None:
        self._path(name).unlink(missing_ok=True)


class KeyringStore:
    def get(self, name: str) -> str | None:
        import keyring

        return keyring.get_password(SERVICE, name)

    def set(self, name: str, value: str) -> None:
        import keyring

        keyring.set_password(SERVICE, name, value)

    def delete(self, name: str) -> None:
        import keyring
        from keyring.errors import PasswordDeleteError

        try:
            keyring.delete_password(SERVICE, name)
        except PasswordDeleteError:
            pass


class ReadOnlyError(RuntimeError):
    """The secret is set in the host's settings and cannot be changed from the app."""


class EnvStore:
    """Cloud: secrets come from the host's secret settings (environment variables), read-only."""

    def __init__(self, values: dict[str, str]) -> None:
        self._values = {name: value for name, value in values.items() if value}

    def get(self, name: str) -> str | None:
        return self._values.get(name)

    def set(self, name: str, value: str) -> None:
        raise ReadOnlyError(name)

    def delete(self, name: str) -> None:
        raise ReadOnlyError(name)


def make_store(kind: str, data_dir: Path) -> SecretStore:
    if kind == "memory":
        return MemoryStore()
    if kind == "file":
        return FileStore(data_dir)
    try:
        import sys

        import keyring
        from keyring.backends.fail import Keyring as FailKeyring

        if sys.platform == "win32":
            # Name the Windows Credential Manager backend directly; the packaged server
            # cannot always discover backends through package metadata.
            from keyring.backends.Windows import WinVaultKeyring

            keyring.set_keyring(WinVaultKeyring())

        if isinstance(keyring.get_keyring(), FailKeyring):
            raise RuntimeError("no system keyring")
        return KeyringStore()
    except Exception as error:  # noqa: BLE001 - any problem means "use the file fallback"
        log.warning("System keyring unavailable (%s); keeping secrets in %s", error, data_dir / "secrets")
        return FileStore(data_dir)
