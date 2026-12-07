"""Passwords (bcrypt) and sign-in tokens (JWT, HS256, key kept in the data folder)."""

import secrets
from datetime import UTC, datetime, timedelta
from pathlib import Path

import bcrypt
import jwt

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("ascii"))
    except ValueError:
        return False


def load_or_create_secret(data_dir: Path) -> str:
    """A random signing key made on first run. Deleting the file signs everyone out."""
    path = data_dir / "signing.key"
    if path.exists():
        return path.read_text(encoding="ascii").strip()
    secret = secrets.token_urlsafe(48)
    path.write_text(secret, encoding="ascii")
    return secret


class LoginGuard:
    """Pauses sign-in for a username after too many wrong passwords in a row.

    Kept in memory: the cloud server runs as one process, and a restart simply
    forgets the count, which is fine for one learner.
    """

    def __init__(self, attempts: int, lock_minutes: int) -> None:
        self.attempts = attempts
        self.lock = timedelta(minutes=lock_minutes)
        self._failures: dict[str, list[datetime]] = {}

    def locked_for(self, username: str, now: datetime | None = None) -> int:
        """Seconds until this username may try again; 0 when it may try now."""
        now = now or datetime.now(UTC)
        recent = [t for t in self._failures.get(username, []) if now - t < self.lock]
        self._failures[username] = recent
        if len(recent) < self.attempts:
            return 0
        return max(1, int((recent[-1] + self.lock - now).total_seconds()))

    def failed(self, username: str, now: datetime | None = None) -> None:
        self._failures.setdefault(username, []).append(now or datetime.now(UTC))

    def succeeded(self, username: str) -> None:
        self._failures.pop(username, None)


def create_token(user_id: int, secret: str, days: int) -> tuple[str, datetime]:
    expires_at = datetime.now(UTC) + timedelta(days=days)
    token = jwt.encode({"sub": str(user_id), "exp": expires_at}, secret, algorithm=ALGORITHM)
    return token, expires_at


def read_token(token: str, secret: str) -> int | None:
    try:
        payload = jwt.decode(token, secret, algorithms=[ALGORITHM], options={"require": ["exp", "sub"]})
        return int(payload["sub"])
    except (jwt.PyJWTError, ValueError):
        return None


def token_expiry(token: str, secret: str) -> datetime | None:
    """When a valid token runs out; None when it isn't valid."""
    try:
        payload = jwt.decode(token, secret, algorithms=[ALGORITHM], options={"require": ["exp", "sub"]})
        return datetime.fromtimestamp(int(payload["exp"]), UTC)
    except (jwt.PyJWTError, ValueError):
        return None
