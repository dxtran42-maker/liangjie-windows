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
