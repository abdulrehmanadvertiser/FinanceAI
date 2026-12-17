"""
Slot extraction for assistant questions (English + Roman Urdu), rule-based.

  period       "this month", "pichle hafte", "last 7 days", "in november", "aaj"
  category     "food", "khane", "petrol", "bijli", ...
  counterparty a name that exists in the user's own transactions ("careem", "KFC")
  language     reply in Roman Urdu if the question is in Roman Urdu
  limit        "last 5 transactions" -> 5

These are small closed vocabularies, so rules are accurate and explainable;
the open-ended part (WHAT is being asked) is the ML intent classifier.
"""
import re
from calendar import monthrange
from datetime import date, timedelta
from typing import Optional

MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august",
     "september", "october", "november", "december"], start=1)}
MONTHS.update({k[:3]: v for k, v in list(MONTHS.items())})

CATEGORY_WORDS = {
    "Food": ["food", "khana", "khane", "khaane", "restaurant", "lunch", "dinner", "breakfast",
             "grocer", "groceries", "chai", "kfc", "mcdonald", "pizza", "foodpanda"],
    "Transportation": ["transport", "petrol", "fuel", "careem", "bykea", "indrive", "uber", "safar",
                       "travel", "rickshaw", "bus", "kiraya"],
    "Shopping": ["shopping", "kapre", "kapray", "clothes", "daraz", "khareedari"],
    "Healthcare": ["health", "medicine", "dawai", "dawa", "doctor", "hospital", "pharmacy", "lab"],
    "Education": ["education", "fees", "fee ", "school", "university", "course", "kitab", "books"],
    "Bills and Utilities": ["bill", "bills", "bijli", "electricity", "gas", "internet", "utility",
                            "utilities", "mobile load", "load", "package"],
    "Entertainment": ["entertainment", "movie", "cinema", "netflix", "spotify", "game"],
    "Cash Withdrawal": ["atm", "cash withdraw", "withdrawal", "cash nikala", "nikale"],
    "Transfer": ["transfer", "bheje", "sent to people"],
}

URDU_MARKERS = {"kitna", "kitne", "kitni", "kya", "hai", "hain", "hua", "hui", "mein", "par", "pe", "ka",
                "ki", "ke", "ko", "kis", "kahan", "batao", "dikhao", "mera", "meri", "mere", "maine",
                "aaj", "kal", "pichle", "pichli", "mahine", "hafte", "saal", "kharch", "kharcha", "paise",
                "aaye", "aya", "diye", "bache", "baqi", "zyada"}


def detect_language(q: str) -> str:
    words = set(re.findall(r"[a-z]+", q.lower()))
    return "ur" if len(words & URDU_MARKERS) >= 2 else "en"


def _month(y: int, m: int):
    return date(y, m, 1), date(y, m, monthrange(y, m)[1])


def extract_period(q: str, today: date) -> Optional[dict]:
    """Return {"start", "end", "label"} or None if the question names no period."""
    q = q.lower()
    week_start = today - timedelta(days=today.weekday())

    m = re.search(r"(?:last|pichle|pichhle|guzishta)\s+(\d{1,3})\s+(?:days?|din)", q)
    if m:
        n = int(m.group(1))
        return {"start": today - timedelta(days=n - 1), "end": today, "label": f"last {n} days"}
    if re.search(r"\b(today|aaj)\b", q):
        return {"start": today, "end": today, "label": "today"}
    if re.search(r"\b(yesterday|kal)\b", q):
        y = today - timedelta(days=1)
        return {"start": y, "end": y, "label": "yesterday"}
    if re.search(r"\b(last|pichle|pichhle|previous)\s+(week|hafte|hafta)\b", q):
        return {"start": week_start - timedelta(days=7), "end": week_start - timedelta(days=1), "label": "last week"}
    if re.search(r"\b(this|is)\s+(week|hafte|hafta)\b", q):
        return {"start": week_start, "end": today, "label": "this week"}
    if re.search(r"\b(last|pichle|pichhle|previous)\s+(month|mahine|mahina)\b", q):
        s, e = _month(*(((today.replace(day=1) - timedelta(days=1)).year,
                         (today.replace(day=1) - timedelta(days=1)).month)))
        return {"start": s, "end": e, "label": "last month"}
    if re.search(r"\b(this|is)\s+(month|mahine|mahina)\b", q):
        s, e = _month(today.year, today.month)
        return {"start": s, "end": e, "label": "this month"}
    if re.search(r"\b(this|is)\s+(year|saal)\b", q):
        return {"start": date(today.year, 1, 1), "end": today, "label": "this year"}
    for word in re.findall(r"[a-z]+", q):
        if word == "may" and not re.search(r"\b(in|of)\s+may\b", q):   # "may" is also a normal word
            continue
        if word in MONTHS:
            mon = MONTHS[word]
            year = today.year if mon <= today.month else today.year - 1
            s, e = _month(year, mon)
            return {"start": s, "end": e, "label": s.strftime("%B %Y")}
    return None


def extract_category(q: str) -> Optional[str]:
    q = " " + q.lower() + " "
    for cat, words in CATEGORY_WORDS.items():
        if any(re.search(r"(?<![a-z])" + re.escape(w.strip()) + r"(?![a-z])", q) for w in words):
            return cat
    return None


def extract_counterparty(q: str, known: list[str]) -> Optional[str]:
    """Match against names that really appear in the user's transactions."""
    ql = q.lower()
    for name in sorted({k for k in known if k}, key=len, reverse=True):
        if len(name) >= 3 and re.search(r"(?<![a-z])" + re.escape(name.lower()) + r"(?![a-z])", ql):
            return name
    return None


def extract_limit(q: str, default: int = 5) -> int:
    m = re.search(r"\b(\d{1,2})\b", q)
    return max(1, min(int(m.group(1)), 50)) if m else default
