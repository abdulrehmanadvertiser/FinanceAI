from fastapi import APIRouter

from ..config import BACKUP_DIR
from ..services import backup

router = APIRouter(prefix="/api/system", tags=["system"])


@router.get("/database")
def database_info():
    """Where the data lives, whether it is healthy, and the available backups."""
    db = backup.sqlite_file()
    return {
        "database_file": str(db) if db else "not SQLite",
        "size_kb": round(db.stat().st_size / 1024, 1) if db and db.exists() else None,
        "integrity_ok": backup.integrity_ok(),
        "backup_folder": str(BACKUP_DIR),
        "backups": [{"file": p.name, "size_kb": round(p.stat().st_size / 1024, 1)} for p in backup.list_backups()],
    }


@router.post("/backup")
def make_backup():
    """Make a backup right now."""
    path = backup.backup_now(force=True)
    return {"backup": str(path) if path else None}
