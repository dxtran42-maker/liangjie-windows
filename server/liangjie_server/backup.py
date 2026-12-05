"""Database backups with SQLite's online backup API (safe while the server runs).

A backup is made at start-up when the newest one is older than a day, and on
request from Settings. The newest 14 are kept in <data folder>/backups.
To restore: close LiangJie, copy a backup over liangjie.db, start LiangJie.
"""

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import Engine

KEEP = 14


def backup_dir(data_dir: Path) -> Path:
    folder = data_dir / "backups"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def list_backups(data_dir: Path) -> list[Path]:
    return sorted(backup_dir(data_dir).glob("liangjie-*.db"), reverse=True)


def make_backup(engine: Engine, data_dir: Path, now: datetime | None = None) -> Path | None:
    if engine.dialect.name != "sqlite":
        return None
    now = now or datetime.now()
    target = backup_dir(data_dir) / f"liangjie-{now:%Y%m%d-%H%M%S}.db"
    raw = engine.raw_connection()
    try:
        source: sqlite3.Connection = raw.driver_connection  # type: ignore[assignment]
        with sqlite3.connect(target) as dest:
            source.backup(dest)
        dest.close()
    finally:
        raw.close()
    for old in list_backups(data_dir)[KEEP:]:
        old.unlink(missing_ok=True)
    return target


def backup_if_due(engine: Engine, data_dir: Path, max_age: timedelta = timedelta(hours=20)) -> Path | None:
    existing = list_backups(data_dir)
    if existing and datetime.now() - datetime.fromtimestamp(existing[0].stat().st_mtime) < max_age:
        return None
    return make_backup(engine, data_dir)
