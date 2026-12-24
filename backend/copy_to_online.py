"""
Copy the transactions and chats from this laptop (SQLite) to the online database (PostgreSQL).

Run from the project root, with .venv activated:
    python backend/copy_to_online.py

It asks for the online database address (from Neon). The laptop database is only
read, never changed. Nothing is copied if the online database already has data,
and if anything goes wrong, nothing is left half-copied.
"""
import sys
from getpass import getpass
from pathlib import Path

from sqlalchemy import create_engine, func, select, text

sys.path.insert(0, str(Path(__file__).resolve().parent))
from app import models  # noqa: E402,F401  (registers the table classes)
from app.config import postgres_url  # noqa: E402
from app.database import Base, engine as laptop  # noqa: E402

TABLES = Base.metadata.sorted_tables            # parents before children


def copy(source, target) -> dict:
    """Copies every row. Returns {table name: number of rows}."""
    Base.metadata.create_all(target)
    copied = {}
    with source.connect() as src, target.begin() as dst:            # one transaction: all or nothing
        for t in TABLES:
            if t.name != "users" and dst.scalar(select(func.count()).select_from(t)):
                raise SystemExit(f"STOPPED: the online database already has data in '{t.name}'. Nothing was changed.")
        dst.execute(Base.metadata.tables["users"].delete())          # only the empty default user
        for t in TABLES:
            rows = [dict(r) for r in src.execute(select(t).order_by(t.c.id)).mappings()]
            if rows:
                dst.execute(t.insert(), rows)
                # the next new row must get a number after the copied ones
                dst.execute(text(f"SELECT setval(pg_get_serial_sequence('{t.name}', 'id'), {rows[-1]['id']})"))
            copied[t.name] = len(rows)
        txn = Base.metadata.tables["transactions"]
        total = select(func.count(), func.coalesce(func.sum(txn.c.amount), 0)).select_from(txn)
        a, b = src.execute(total).one(), dst.execute(total).one()
        if a[0] != b[0] or abs(a[1] - b[1]) > 0.01:
            raise SystemExit("STOPPED: the copy does not match the laptop. Nothing was changed online.")
    return copied


def main():
    if laptop.dialect.name != "sqlite":
        raise SystemExit("FINANCEAI_DATABASE_URL is set in this window. Open a new PowerShell window and try again.")
    if not Path(laptop.url.database).exists():
        raise SystemExit(f"No database found at {laptop.url.database}")
    print("Laptop database:", laptop.url.database)
    url = getpass("Paste the Neon address (it stays invisible) and press Enter: ").strip().strip("'\"")
    if not url.startswith(("postgres://", "postgresql://")):
        raise SystemExit("That is not a database address. It must start with postgresql://")
    copied = copy(laptop, create_engine(postgres_url(url)))
    print("Done. Copied:", ", ".join(f"{n} {name}" for name, n in copied.items()))


if __name__ == "__main__":
    main()
