from datetime import datetime

from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import BACKUP_DIR
from ..database import Base, get_db
from ..services import backup

router = APIRouter(prefix="/api/system", tags=["system"])


@router.get("/database")
def database_info():
    """Where the data lives, whether it is healthy, and the available backups."""
    db = backup.sqlite_file()
    if db is None:
        return {"online": True}          # PostgreSQL: no local file, no local backups
    return {
        "online": False,
        "database_file": str(db),
        "size_kb": round(db.stat().st_size / 1024, 1) if db.exists() else None,
        "integrity_ok": backup.integrity_ok(),
        "backup_folder": str(BACKUP_DIR),
        "backups": [{"file": p.name, "size_kb": round(p.stat().st_size / 1024, 1)} for p in backup.list_backups()],
    }


@router.post("/backup")
def make_backup():
    """Make a backup right now."""
    path = backup.backup_now(force=True)
    return {"backup": str(path) if path else None}


@router.get("/export")
def export(db: Session = Depends(get_db)):
    """Everything in the database as one JSON file, to keep as your own copy."""
    data = {t.name: [dict(r) for r in db.execute(select(t).order_by(t.c.id)).mappings()]
            for t in Base.metadata.sorted_tables}
    name = f"financeai-{datetime.now():%Y%m%d-%H%M}.json"
    return JSONResponse(jsonable_encoder(data), headers={"Content-Disposition": f'attachment; filename="{name}"'})
