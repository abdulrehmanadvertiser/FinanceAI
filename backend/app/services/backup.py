"""
Database safety: automatic backups, integrity check, one-time move of the
database file out of OneDrive.

SQLite's own backup API is used (not a plain file copy), so a backup is always
a complete, consistent snapshot even while the app is writing.
"""
import logging
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from ..config import (BACKUP_DIR, BACKUP_MIN_INTERVAL_MINUTES, BACKUPS_TO_KEEP, DATABASE_LOCATION_OVERRIDDEN,
                      DATABASE_URL, LEGACY_DB_PATH)

log = logging.getLogger("financeai.backup")


def sqlite_file() -> Optional[Path]:
    """Path of the SQLite file, or None if the database is not SQLite."""
    prefix = "sqlite:///"
    return Path(DATABASE_URL[len(prefix):]) if DATABASE_URL.startswith(prefix) else None


def _copy(src: Path, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(src) as s, sqlite3.connect(dest) as d:
        s.backup(d)                       # consistent snapshot, safe during writes
    d.close()
    s.close()


def migrate_legacy_location() -> Optional[str]:
    """If the database has moved (e.g. out of OneDrive) and the new file does not
    exist yet, copy the old one there. The old file is left untouched."""
    db = sqlite_file()
    if DATABASE_LOCATION_OVERRIDDEN:        # tests / custom setups: never copy real data into them
        return None
    if db is None or db.exists() or not LEGACY_DB_PATH.exists() or db.resolve() == LEGACY_DB_PATH.resolve():
        return None
    _copy(LEGACY_DB_PATH, db)
    msg = f"Database moved: copied {LEGACY_DB_PATH} -> {db} (old file kept as it was)"
    log.warning(msg)
    return msg


def integrity_ok() -> bool:
    db = sqlite_file()
    if db is None or not db.exists():
        return True
    with sqlite3.connect(db) as c:
        result = c.execute("PRAGMA integrity_check").fetchone()[0]
    c.close()
    if result != "ok":
        log.error("DATABASE INTEGRITY PROBLEM: %s - restore a file from %s", result, BACKUP_DIR)
    return result == "ok"


def list_backups() -> list[Path]:
    if not BACKUP_DIR.exists():
        return []
    return sorted(BACKUP_DIR.glob("financeai-*.db"), reverse=True)


def backup_now(force: bool = False) -> Optional[Path]:
    """Make a backup (unless one was made less than an hour ago) and keep the newest 14."""
    db = sqlite_file()
    if db is None or not db.exists():
        return None
    existing = list_backups()
    if existing and not force:
        age = datetime.now() - datetime.fromtimestamp(existing[0].stat().st_mtime)
        if age < timedelta(minutes=BACKUP_MIN_INTERVAL_MINUTES):
            return None
    dest = BACKUP_DIR / f"financeai-{datetime.now():%Y%m%d-%H%M%S}.db"
    _copy(db, dest)
    for old in list_backups()[BACKUPS_TO_KEEP:]:
        try:
            old.unlink()
        except OSError:
            pass
    log.info("Backup written: %s", dest)
    return dest
