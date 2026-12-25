"""
Central settings. Every value can be overridden with an environment variable,
so switching SQLite -> PostgreSQL later is ONE setting, not a code change:

    $env:FINANCEAI_DATABASE_URL = "postgresql+psycopg://user:pass@localhost:5432/financeai"
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # project root (FinanceAI/)


def _default_data_dir() -> Path:
    """Where the LIVE database file lives.
    On Windows: %LOCALAPPDATA%\\FinanceAI - outside OneDrive. A sync tool that copies
    a database file while it is being written can corrupt it, so the live file
    must not sit in a synced folder. (Backups go INTO the synced project folder.)"""
    if os.name == "nt" and os.getenv("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "FinanceAI"
    return ROOT / "data"


DATA_DIR = Path(os.getenv("FINANCEAI_DATA_DIR", _default_data_dir()))
DATABASE_URL = os.getenv(
    "FINANCEAI_DATABASE_URL",
    f"sqlite:///{(DATA_DIR / 'financeai.db').as_posix()}",
)


def postgres_url(url: str) -> str:
    """Hosting companies give "postgresql://..." - SQLAlchemy also needs the driver name (psycopg)."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


DATABASE_URL = postgres_url(DATABASE_URL.strip())

# Login (see auth.py). The Dockerfile sets FINANCEAI_ONLINE: online, every person logs in with their email.
SECRET = os.getenv("FINANCEAI_SECRET", "")
LOGIN_REQUIRED = "FINANCEAI_ONLINE" in os.environ
# The email that owns the data created before logins existed (user id 1). Must be set online.
OWNER_EMAIL = os.getenv("FINANCEAI_OWNER_EMAIL", "").strip().lower()
# Sending the 6-digit login code by email (any SMTP server, e.g. Gmail with an app password).
SMTP_HOST = os.getenv("FINANCEAI_SMTP_HOST", "").strip()
SMTP_PORT = int(os.getenv("FINANCEAI_SMTP_PORT", "587"))
SMTP_USER = os.getenv("FINANCEAI_SMTP_USER", "").strip()
SMTP_PASSWORD = os.getenv("FINANCEAI_SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("FINANCEAI_SMTP_FROM", SMTP_USER).strip()
# Testing only: print the code in the server log instead of emailing it. Never set this online.
PRINT_LOGIN_CODES = os.getenv("FINANCEAI_PRINT_LOGIN_CODES") == "1"

# The built React app. If this folder exists, FastAPI serves it too (one address for everything).
FRONTEND_DIST = Path(os.getenv("FINANCEAI_FRONTEND_DIST", ROOT / "frontend/dist"))
# True when a test or the user chose another database: then nothing is ever copied into it.
DATABASE_LOCATION_OVERRIDDEN = any(k in os.environ for k in ("FINANCEAI_DATABASE_URL", "FINANCEAI_DATA_DIR"))
# Old location (before the move out of OneDrive). Copied once to DATA_DIR if needed.
LEGACY_DB_PATH = ROOT / "data" / "financeai.db"

# Backups: finished, closed copies - safe to sync with OneDrive (= free cloud copy).
BACKUP_DIR = Path(os.getenv("FINANCEAI_BACKUP_DIR", ROOT / "data" / "backups"))
BACKUPS_TO_KEEP = 14
BACKUP_MIN_INTERVAL_MINUTES = 60      # at most one automatic backup per hour
NER_MODEL_PATH = Path(os.getenv("FINANCEAI_NER_MODEL", ROOT / "ml/models/ner_v2_seed1/model-best"))
INTENT_MODEL_PATH = Path(os.getenv("FINANCEAI_INTENT_MODEL", ROOT / "ml/models/intent_clf.joblib"))
CATEGORY_MODEL_PATH = Path(os.getenv("FINANCEAI_CATEGORY_MODEL", ROOT / "ml/models/category_clf.joblib"))

CATEGORIES = [
    "Food", "Transportation", "Shopping", "Healthcare", "Education",
    "Bills and Utilities", "Entertainment", "Cash Withdrawal",
    "Transfer", "Self Transfer", "Income", "Other",
]

# The React dev server (Vite) runs on port 5173 and must be allowed to call the API.
CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]
