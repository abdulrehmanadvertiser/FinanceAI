"""Database connection (SQLAlchemy). Works with SQLite now and PostgreSQL later."""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import DATA_DIR, DATABASE_URL

_is_sqlite = DATABASE_URL.startswith("sqlite")
engine = create_engine(
    DATABASE_URL,
    # SQLite allows one thread per connection by default; FastAPI uses several.
    connect_args={"check_same_thread": False} if _is_sqlite else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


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
    """Create the tables if they do not exist, and make sure the default user exists."""
    if _is_sqlite:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
    from . import models  # noqa: F401  (registers the table classes)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.get(models.User, 1) is None:
            db.add(models.User(id=1, name=""))
            db.commit()
