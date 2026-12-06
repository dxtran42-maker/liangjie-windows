from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel

from ..backup import backup_dir, list_backups, make_backup
from ..deps import UserDep

router = APIRouter(prefix="/backups", tags=["backups"])


class BackupOut(BaseModel):
    name: str
    size_bytes: int
    created_at: datetime


class BackupList(BaseModel):
    folder: str
    backups: list[BackupOut]


def _out(path) -> BackupOut:
    stat = path.stat()
    return BackupOut(name=path.name, size_bytes=stat.st_size, created_at=datetime.fromtimestamp(stat.st_mtime, UTC))


@router.get("", response_model=BackupList)
def backups(request: Request, _: UserDep) -> BackupList:
    data_dir = request.app.state.settings.resolved_data_dir()
    return BackupList(folder=str(backup_dir(data_dir)), backups=[_out(p) for p in list_backups(data_dir)])


@router.post("", response_model=BackupOut, status_code=status.HTTP_201_CREATED)
def create(request: Request, _: UserDep) -> BackupOut:
    path = make_backup(request.app.state.engine, request.app.state.settings.resolved_data_dir())
    if path is None:
        raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, detail="Backups need the SQLite database.")
    return _out(path)
