"""
Transaction categorization helpers (used by training AND by the backend).

Two steps decide a transaction's category:
  1. ML classifier (TF-IDF + Logistic Regression) reads the TEXT and predicts
     Food, Transfer, Income, Bills and Utilities, ...
  2. Self-transfer RULE: if the other party is the account owner himself,
     a Transfer/Income becomes "Self Transfer". The text alone cannot tell
     this ("sent to AHMED RAZA" looks the same whether or not you are Ahmed),
     but the app knows the user's name, so a rule is the right tool.
"""
import re
from pathlib import Path
from typing import Optional

GREETING = re.compile(r"^\s*(dear|hey)\s+[^,]+,\s*", re.I)   # "Dear AHMED RAZA, " / "Hey AHMED, "


def clean_for_classifier(text: str) -> str:
    """Lowercase, drop the greeting (it contains the user's own name) and replace
    every number with '#'. Amounts, dates and IDs say nothing about the category,
    and without this the model could memorize random numbers."""
    text = GREETING.sub("", text)
    text = text.lower()
    return re.sub(r"\d+", "#", text)


def is_self_transfer(text: str, owner_name: Optional[str]) -> bool:
    """owner_name may hold several spellings separated by commas, because banks
    write the same person differently: "ABDUR REHMAN, ABDUL REHMAN"."""
    if not owner_name:
        return False
    body = GREETING.sub("", text).upper()
    for name in owner_name.split(","):
        name = " ".join(name.split()).upper()
        if len(name.split()) < 2:      # one word like "ABDUL" would also match "ABDUL HAMEED"
            continue
        if re.search(r"(?<![A-Z])" + re.escape(name) + r"(?![A-Z])", body):
            return True
    return False


def final_category(text_category: str, text: str, owner_name: Optional[str]) -> str:
    if text_category in ("Transfer", "Income") and is_self_transfer(text, owner_name):
        return "Self Transfer"
    return text_category


_model = None

def load_model(path: Optional[Path] = None):
    """Load the trained classifier once (joblib file from train_category_clf.py)."""
    global _model
    if _model is None:
        import joblib
        path = path or Path(__file__).resolve().parents[3] / "ml/models/category_clf.joblib"
        _model = joblib.load(path)
    return _model


def categorize(text: str, owner_name: Optional[str] = None) -> dict:
    model = load_model()
    probs = model.predict_proba([text])[0]
    best = probs.argmax()
    text_cat = model.classes_[best]
    return {"category": final_category(text_cat, text, owner_name),
            "text_category": text_cat, "confidence": float(probs[best])}
