"""The PC's side of Cloud sync: talks to the cloud server and merges what comes back.

Runs inside the PC's own server, so the desktop app keeps working with no
internet at all. A background thread syncs a little while after each change,
every five minutes while the app is open, and when asked from Settings.
"""

from __future__ import annotations

import json
import logging
import threading
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import FastAPI
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from . import sync
from .models import SyncMeta, User

log = logging.getLogger(__name__)

TOKEN = "cloud_token"
EVERY = timedelta(minutes=5)
SETTLE_SECONDS = 20  # wait this long after a change, so a review session goes up in one batch
TIMEOUT_SECONDS = 90  # the free cloud server can take about a minute to wake up
REFRESH_AFTER = timedelta(days=7)

# (method, url, json body or None, token or None) -> (HTTP status, parsed JSON body)
Transport = Callable[[str, str, dict[str, Any] | None, str | None], tuple[int, Any]]

changed = threading.Event()


@event.listens_for(Session, "after_commit")
def _after_commit(session: Session) -> None:
    if session.info.pop("local_change", False):
        changed.set()


@event.listens_for(Session, "before_flush")
def _note_local_change(session: Session, _context, _instances) -> None:  # type: ignore[no-untyped-def]
    if session.info.get(sync.REMOTE) is None and any(isinstance(obj, sync.TRACKED) for obj in (*session.new, *session.dirty, *session.deleted)):
        session.info["local_change"] = True


class CloudError(Exception):
    def __init__(self, message: str, status: int = 502) -> None:
        super().__init__(message)
        self.status = status


def http_transport(method: str, url: str, body: dict[str, Any] | None, token: str | None) -> tuple[int, Any]:
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json", "Accept": "application/json"})
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310 - the learner's own server
            return response.status, json.loads(response.read() or b"null")
    except urllib.error.HTTPError as error:
        try:
            return error.code, json.loads(error.read() or b"null")
        except ValueError:
            return error.code, None
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise CloudError(f"The cloud server can't be reached ({getattr(error, 'reason', error)}).", 503) from error


def _transport(app: FastAPI) -> Transport:
    return getattr(app.state, "cloud_transport", None) or http_transport


def _detail(body: Any, fallback: str) -> str:
    return body.get("detail", fallback) if isinstance(body, dict) and isinstance(body.get("detail"), str) else fallback


# Stored state -----------------------------------------------------------------------

def _meta(session: Session) -> dict[str, str]:
    return {row.key: row.value for row in session.scalars(select(SyncMeta))}


def _save(session: Session, **values: Any) -> None:
    for key, value in values.items():
        row = session.get(SyncMeta, key) or SyncMeta(key=key)
        row.value = "" if value is None else str(value)
        session.add(row)
    session.commit()


def _token(app: FastAPI) -> str | None:
    return app.state.secrets.get(TOKEN)


def status(app: FastAPI, session: Session, user: User) -> dict[str, Any]:
    meta = _meta(session)
    connected = bool(meta.get("url")) and bool(_token(app))
    waiting = 0
    if connected:
        waiting = len(sync.changes_since(session, user, int(meta.get("pushed") or 0), limit=10_000)[0])
    last = meta.get("last_sync_at")
    return {"connected": connected, "url": meta.get("url", ""), "last_sync_at": datetime.fromisoformat(last) if last else None,
            "last_error": meta.get("last_error", ""), "waiting": waiting}


# Connecting ---------------------------------------------------------------------------

def connect(app: FastAPI, user: User, url: str, password: str, setup_code: str | None) -> None:
    """Sign in to the cloud server as this PC's user, creating the account there the first time."""
    send = _transport(app)
    code, health = send("GET", f"{url}/v1/health", None, None)
    if code != 200 or not isinstance(health, dict) or health.get("mode") != "cloud":
        raise CloudError("That address doesn't answer like a LiangJie cloud server. Check it in your Render dashboard.", 400)
    _, auth = send("GET", f"{url}/v1/auth/status", None, None)
    fresh = False
    if isinstance(auth, dict) and not auth.get("has_users"):
        if not setup_code:
            raise CloudError("The cloud server has no account yet: enter the setup code you chose in Render.", 400)
        code, body = send("POST", f"{url}/v1/auth/register", {"username": user.username, "password": password,
                                                              "display_name": user.display_name, "setup_code": setup_code}, None)
        if code != 201:
            raise CloudError(_detail(body, "The cloud server refused the new account."), 400 if code < 500 else 502)
        fresh = True
    else:
        code, body = send("POST", f"{url}/v1/auth/login", {"username": user.username, "password": password}, None)
        if code != 200:
            message = _detail(body, "The cloud server refused the sign-in.")
            if code == 401:
                message = "The cloud server's account has a different username or password from this PC."
            raise CloudError(message, 400 if code < 500 else 502)
    app.state.secrets.set(TOKEN, body["access_token"])
    with app.state.session_factory() as session:
        previous = _meta(session).get("url")
        values: dict[str, Any] = {"url": url, "token_at": datetime.now(UTC).isoformat(), "last_error": "", "user_id": user.id}
        if previous != url or fresh:
            # A different or empty cloud server: start from the beginning in both directions.
            values.update(cursor=0, pushed=0, last_sync_at="")
        if fresh:
            # An empty cloud server gets everything on this PC, including what once came from the cloud.
            local = session.get(User, user.id)
            if local is not None:
                sync.mark_all_unsent(session, local)
        _save(session, **values)


def disconnect(app: FastAPI) -> None:
    try:
        app.state.secrets.delete(TOKEN)
    except Exception:  # noqa: BLE001 - nothing to forget
        pass
    with app.state.session_factory() as session:
        _save(session, url="", last_error="")


# Syncing ------------------------------------------------------------------------------

def _lock(app: FastAPI) -> threading.Lock:
    lock = getattr(app.state, "sync_lock", None)
    if lock is None:
        lock = app.state.sync_lock = threading.Lock()
    return lock


def sync_now(app: FastAPI) -> bool:
    """Swap changes with the cloud server. Returns True when it worked; errors are kept for Settings."""
    with _lock(app):
        with app.state.session_factory() as session:
            meta = _meta(session)
            url, token = meta.get("url"), _token(app)
            if not url or not token:
                return False
            user = session.get(User, int(meta.get("user_id") or 0)) or session.scalar(select(User).order_by(User.id))
            if user is None:
                return False
            try:
                _exchange(app, session, user, url, token, meta)
            except CloudError as error:
                session.rollback()
                _save(session, last_error=str(error))
                log.info("Cloud sync failed: %s", error)
                return False
            except Exception as error:  # noqa: BLE001 - keep the app running and say what happened
                session.rollback()
                log.exception("Cloud sync failed")
                _save(session, last_error=f"Sync hit a problem: {error}")
                return False
            _save(session, last_sync_at=datetime.now(UTC).isoformat(), last_error="")
            _refresh_token(app, session, url, token, meta)
            return True


def _exchange(app: FastAPI, session: Session, user: User, url: str, token: str, meta: dict[str, str]) -> None:
    send = _transport(app)
    cursor, pushed = int(meta.get("cursor") or 0), int(meta.get("pushed") or 0)
    for _ in range(1000):  # a safety stop; one round moves up to a page each way
        changes, upto, more_here = sync.changes_since(session, user, pushed)
        code, body = send("POST", f"{url}/v1/sync", {"cursor": cursor, "changes": changes}, token)
        if code == 401:
            raise CloudError("The cloud sign-in has run out. Connect again in Settings with your password.")
        if code != 200 or not isinstance(body, dict):
            raise CloudError(_detail(body, f"The cloud server answered {code}."))
        # Merge the cloud's changes; anything on this PC newer than what was just sent keeps its number.
        session.info[sync.REMOTE] = upto
        try:
            sync.apply_changes(session, user, body["changes"])
            session.commit()
        finally:
            session.info.pop(sync.REMOTE, None)
        cursor, pushed = int(body["cursor"]), upto
        _save(session, cursor=cursor, pushed=pushed)
        if not more_here and not body.get("more"):
            return
    raise CloudError("Sync stopped early; it will carry on next time.")


def _refresh_token(app: FastAPI, session: Session, url: str, token: str, meta: dict[str, str]) -> None:
    """Keep the cloud sign-in fresh (it lasts 30 days) while the PC syncs."""
    issued = meta.get("token_at")
    if issued and datetime.now(UTC) - datetime.fromisoformat(issued) < REFRESH_AFTER:
        return
    try:
        code, body = _transport(app)("POST", f"{url}/v1/auth/refresh", None, token)
    except CloudError:
        return
    if code == 200 and isinstance(body, dict) and body.get("access_token"):
        app.state.secrets.set(TOKEN, body["access_token"])
        _save(session, token_at=datetime.now(UTC).isoformat())


def run_background(app: FastAPI, stop: threading.Event) -> None:
    """Sync shortly after changes and every five minutes, until ``stop`` is set."""
    sync_now(app)
    while not stop.is_set():
        changed.wait(EVERY.total_seconds())
        if stop.wait(SETTLE_SECONDS if changed.is_set() else 0):
            return
        changed.clear()
        try:
            sync_now(app)
        except Exception:  # noqa: BLE001 - never let the sync thread die
            log.exception("Cloud sync crashed")
