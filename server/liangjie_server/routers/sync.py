"""Sync endpoints.

``POST /v1/sync`` is the hub side, used by the PC and the phone to swap changes
with the cloud server. ``/v1/cloud`` is the PC side: connect this PC to the
cloud server, see how sync is doing, and sync now.
"""

from datetime import datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel, Field

from .. import sync, sync_client
from ..deps import SessionDep, UserDep
from ..security import verify_password

router = APIRouter(tags=["sync"])


class SyncIn(BaseModel):
    # The last change number this device has received from here (0 the first time).
    cursor: int = Field(0, ge=0)
    # This device's changes since its last sync, in the shape sync.changes_since gives.
    changes: list[dict[str, Any]] = Field(default_factory=list, max_length=2000)
    # The phone only sends (its reviews made offline); it reads everything else from the API.
    pull: bool = True


class SyncOut(BaseModel):
    cursor: int
    more: bool
    changes: list[dict[str, Any]]
    applied: int
    server_time: datetime


@router.post("/sync", response_model=SyncOut)
def exchange(body: SyncIn, user: UserDep, session: SessionDep) -> SyncOut:
    try:
        applied = sync.apply_changes(session, user, body.changes)
    except (KeyError, ValueError, TypeError) as error:
        session.rollback()
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"A change could not be read: {error}") from error
    session.commit()
    if not body.pull:
        return SyncOut(cursor=body.cursor, more=False, changes=[], applied=applied, server_time=datetime.now().astimezone())
    changes, cursor, more = sync.changes_since(session, user, body.cursor)
    return SyncOut(cursor=cursor, more=more, changes=changes, applied=applied, server_time=datetime.now().astimezone())


@router.get("/export")
def export(user: UserDep, session: SessionDep) -> Response:
    """Everything this learner has done, as one JSON file to keep."""
    import json

    records: list[dict[str, Any]] = []
    since, more = -1, True
    while more:
        page, since, more = sync.changes_since(session, user, since, limit=5000)
        records.extend(page)
    stamp = datetime.now().astimezone()
    body = {"app": "LiangJie", "format": 1, "exported_at": stamp.isoformat(), "username": user.username, "records": records}
    name = f"liangjie-{user.username}-{stamp:%Y%m%d}.json"
    return Response(json.dumps(body, ensure_ascii=False, indent=1), media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"})


# The PC's side --------------------------------------------------------------------

class CloudStatus(BaseModel):
    available: bool  # False on the cloud server itself
    connected: bool
    url: str
    last_sync_at: datetime | None
    last_error: str
    # Changes on this PC not yet sent to the cloud.
    waiting: int


class ConnectIn(BaseModel):
    url: str = Field(min_length=8, max_length=200, pattern=r"^https?://[A-Za-z0-9.\-:]+/?$")
    # This PC's password: the cloud account uses the same username and password.
    password: str = Field(min_length=1, max_length=128)
    # Needed only the first time, when the account is created on the cloud server.
    setup_code: str | None = Field(None, max_length=200)


def _pc_only(request: Request) -> None:
    if request.app.state.settings.cloud:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Cloud sync is set up from the PC.")


@router.get("/cloud", response_model=CloudStatus)
def cloud_status(request: Request, user: UserDep, session: SessionDep) -> CloudStatus:
    if request.app.state.settings.cloud:
        return CloudStatus(available=False, connected=False, url="", last_sync_at=None, last_error="", waiting=0)
    return CloudStatus(available=True, **sync_client.status(request.app, session, user))


@router.post("/cloud", response_model=CloudStatus)
def connect(body: ConnectIn, request: Request, user: UserDep, session: SessionDep) -> CloudStatus:
    _pc_only(request)
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="That is not this PC's password.")
    try:
        sync_client.connect(request.app, user, body.url.rstrip("/"), body.password, body.setup_code)
    except sync_client.CloudError as error:
        raise HTTPException(error.status, detail=str(error)) from error
    sync_client.sync_now(request.app)
    session.expire_all()
    return CloudStatus(available=True, **sync_client.status(request.app, session, user))


@router.post("/cloud/sync", response_model=CloudStatus)
def sync_now(request: Request, user: UserDep, session: SessionDep) -> CloudStatus:
    _pc_only(request)
    sync_client.sync_now(request.app)
    session.expire_all()
    return CloudStatus(available=True, **sync_client.status(request.app, session, user))


@router.delete("/cloud", status_code=status.HTTP_204_NO_CONTENT)
def disconnect(request: Request, _: UserDep) -> None:
    _pc_only(request)
    sync_client.disconnect(request.app)
