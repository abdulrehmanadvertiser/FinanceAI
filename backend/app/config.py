"""
Central settings. Every value can be overridden with an environment variable,
so switching SQLite -> PostgreSQL later is ONE setting, not a code change:

    $env:FINANCEAI_DATABASE_URL = "postgresql+psycopg://user:pass@localhost:5432/financeai"
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # project root (FinanceAI/)
DATA_DIR = ROOT / "data"

DATABASE_URL = os.getenv(
    "FINANCEAI_DATABASE_URL",
    f"sqlite:///{(DATA_DIR / 'financeai.db').as_posix()}",
)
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
