"""Database connection (SQLAlchemy). Works with SQLite now and PostgreSQL later."""
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import DATABASE_URL

_is_sqlite = DATABASE_URL.startswith("sqlite")
engine = create_engine(
    DATABASE_URL,
    # SQLite allows one thread per connection by default; FastAPI uses several.
    # PostgreSQL: online databases sleep when idle and may sit behind a connection pooler.
    connect_args={"check_same_thread": False} if _is_sqlite else {"prepare_threshold": None},
    pool_pre_ping=not _is_sqlite,        # replace a connection that was closed while the database slept
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

if _is_sqlite:
    @event.listens_for(engine, "connect")
    def _sqlite_safety(dbapi_conn, _record):
        """Settings applied to every SQLite connection:
        WAL            - writes go to a journal first; a crash never leaves a half-written file
        synchronous    - FULL: a commit is on the disk before the API answers "saved"
        foreign_keys   - SQLite ignores relations unless this is ON
        busy_timeout   - wait (5 s) instead of failing when another write is in progress"""
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA synchronous=FULL")
        cur.execute("PRAGMA foreign_keys=ON")
        cur.execute("PRAGMA busy_timeout=5000")
        cur.close()


class Base(DeclarativeBase):
    """All table classes inherit from this."""


def get_db():
    """FastAPI dependency: one database session per request, always closed."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Runs once at server start:
    1. move the database out of the old location if needed (one time)
    2. check the file is healthy, 3. back it up, 4. create any new tables,
    5. make sure the default user exists."""
    from .services import backup
    db_file = backup.sqlite_file()
    if db_file is not None:
        db_file.parent.mkdir(parents=True, exist_ok=True)
        backup.migrate_legacy_location()
        backup.integrity_ok()
        backup.backup_now()
    from . import models  # noqa: F401  (registers the table classes)
    Base.metadata.create_all(engine)       # adds NEW tables only; never drops or changes data
    _add_user_email_column()
    with SessionLocal() as db:
        if db.get(models.User, 1) is None:
            db.add(models.User(id=1, name=""))
            db.commit()


def _add_user_email_column():
    """Older databases have no email column yet. Add it once (safe to run again)."""
    from sqlalchemy import inspect, text
    columns = {c["name"] for c in inspect(engine).get_columns("users")}
    if "email" not in columns:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE users ADD COLUMN email VARCHAR(254)"))
            conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_email ON users (email)"))
