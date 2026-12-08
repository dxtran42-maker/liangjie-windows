from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel

from .. import __version__
from ..db import database_ok

router = APIRouter(tags=["health"])


class Health(BaseModel):
    status: Literal["ok"]
    version: str
    database: Literal["ok", "error"]
    mode: Literal["local", "cloud"] = "local"
    server_time: datetime


@router.get("/health", response_model=Health)
def health(request: Request) -> Health:
    return Health(
        status="ok",
        version=__version__,
        database="ok" if database_ok(request.app.state.engine) else "error",
        server_time=datetime.now(UTC),
        mode=request.app.state.settings.mode,
    )
