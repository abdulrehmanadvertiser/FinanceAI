"""
The NLP pipeline: SMS text  ->  structured transaction.

Hybrid design, chosen from our own evaluation (docs/results/extraction_comparison.md):
  1. Regex extracts the fixed-shape fields (amount, date, time, TID, channel,
     fee, balance, direction). It was the most accurate and the most stable.
  2. NER fills any field the regex could not find (e.g. "Trx ID 6120..." with
     no colon), and is the ONLY source for names (person / merchant).
  3. The category classifier + self-transfer rule decide the category.
The result says which method produced each field ("sources"), so mistakes can
be traced and explained.
"""
import hashlib
import re
from datetime import date, time
from functools import lru_cache
from typing import Optional

from ..config import CATEGORY_MODEL_PATH, NER_MODEL_PATH
from ..nlp import categorizer
from ..nlp.preprocess import normalize_channel, normalize_text, parse_amount, parse_date, parse_time
from ..nlp.regex_extractor import extract


@lru_cache(maxsize=1)
def _ner():
    """Load the spaCy NER model once. Returns None if it has not been trained yet,
    so the app still works (regex only) on a fresh machine."""
    if not NER_MODEL_PATH.exists():
        return None
    import spacy
    from ..nlp import tokenizer  # noqa: F401  registers our custom tokenizer
    return spacy.load(NER_MODEL_PATH)


def _ner_entities(text: str) -> dict:
    nlp = _ner()
    found = {}
    if nlp is not None:
        for ent in nlp(text).ents:
            found.setdefault(ent.label_, ent.text.strip(" .,"))
    return found


def parse_message(text: str, owner_name: Optional[str] = None) -> dict:
    text = normalize_text(text)
    rx = extract(text).to_dict()
    ents = _ner_entities(text)
    sources = {}

    def pick(field, ner_value):
        if rx.get(field) is not None:
            sources[field] = "regex"
            return rx[field]
        if ner_value is not None:
            sources[field] = "ner"
            return ner_value
        return None

    amount = pick("amount", parse_amount(ents["AMOUNT"]) if "AMOUNT" in ents else None)
    date_s = pick("date", parse_date(ents["DATE"]) if "DATE" in ents else None)
    time_s = pick("time", parse_time(ents["TIME"]) if "TIME" in ents else None)
    tid = pick("txn_id", re.sub(r"\D", "", ents.get("TXN_ID", "")) or None)
    channel = pick("channel", normalize_channel(ents.get("CHANNEL")))
    fee = pick("fee", parse_amount(ents["FEE"]) if "FEE" in ents else None)
    balance = pick("balance", parse_amount(ents["BALANCE"]) if "BALANCE" in ents else None)

    if "MERCHANT" in ents:
        counterparty, cp_type = ents["MERCHANT"], "merchant"
    elif "PERSON" in ents:
        counterparty, cp_type = ents["PERSON"], "person"
    else:
        counterparty, cp_type = None, None
    if counterparty:
        sources["counterparty"] = "ner"

    cat = {"category": "Other", "text_category": "Other", "confidence": None}
    if CATEGORY_MODEL_PATH.exists():
        categorizer.load_model(CATEGORY_MODEL_PATH)
        cat = categorizer.categorize(text, owner_name)
    category_source = "rule" if cat["category"] != cat["text_category"] else "model"

    direction = rx["direction"]
    if direction:
        sources["direction"] = "regex"
    else:   # e.g. "withdrawn": fall back to the category
        direction = "credit" if cat["text_category"] == "Income" else "debit"
        sources["direction"] = "category"

    return {
        "amount": amount, "currency": "PKR", "direction": direction,
        "date": date_s, "time": time_s, "txn_ref": tid, "channel": channel,
        "fee": fee, "balance": balance,
        "counterparty": counterparty, "counterparty_type": cp_type,
        "category": cat["category"], "category_confidence": cat["confidence"],
        "category_source": category_source,
        "sources": sources, "raw_text": text,
        "ner_available": _ner() is not None,
    }


def dedupe_key(parsed: dict) -> str:
    """Same bank TID + amount + date = same transaction. Messages without a TID
    (e.g. Meezan 'received' SMS) fall back to a hash of the normalized text."""
    if parsed.get("txn_ref"):
        return f"tid:{parsed['txn_ref']}:{parsed['amount']}:{parsed['date']}"
    digest = hashlib.sha1(parsed["raw_text"].lower().encode("utf-8")).hexdigest()[:24]
    return f"txt:{digest}"


def to_date(s: Optional[str]) -> Optional[date]:
    return date.fromisoformat(s) if s else None


def to_time(s: Optional[str]) -> Optional[time]:
    return time.fromisoformat(s) if s else None
