"""
The natural-language assistant.

  question --> intent classifier (ML: what is asked?)
           --> query parser (rules: which period / category / person?)
           --> numbers computed from the database (services/reports.py)
           --> answer from a fixed template, in English or Roman Urdu

No language model ever writes a number: every figure in an answer comes from
the stored transactions, and the response includes the data it used, so the
answer can always be checked.
"""
import re
from datetime import date, timedelta
from functools import lru_cache

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import CATEGORIES, INTENT_MODEL_PATH
from ..models import Transaction
from ..nlp.query_parser import (detect_language, extract_category, extract_counterparty, extract_limit,
                                extract_period, squeeze, _month)
from . import reports

# Below this the classifier is guessing. Real use showed answers at 34-39% were
# wrong, so we ask the user to rephrase instead of answering confidently.
MIN_CONFIDENCE = 0.35
EXPENSE_CATEGORIES = [c for c in CATEGORIES if c not in ("Income", "Self Transfer", "Transfer", "Other")]
# matched against squeeze(question): "smallest" becomes "smalest", "chhoti" becomes "choti"
SMALLEST_WORDS = r"\b(smal\w*|least|lowest|minimum|min|kam|ch?h?ot[ia]|tiniest)\b"
UNSURE_BELOW = 0.55   # between MIN_CONFIDENCE and this: answer, but say what we understood


@lru_cache(maxsize=1)
def _intent_model():
    import joblib
    return joblib.load(INTENT_MODEL_PATH) if INTENT_MODEL_PATH.exists() else None


def classify(question: str):
    model = _intent_model()
    if model is None:
        return "help", 0.0
    probs = model.predict_proba([question])[0]
    i = probs.argmax()
    return str(model.classes_[i]), float(probs[i])


def rs(x: float) -> str:
    return f"Rs {x:,.0f}"


def _label(period, lang):
    if lang != "ur":
        return period["label"]
    return {"today": "aaj", "yesterday": "kal", "this week": "is hafte", "last week": "pichle hafte",
            "this month": "is mahine", "last month": "pichle mahine", "this year": "is saal"}.get(
        period["label"], period["label"].replace("last", "pichle").replace("days", "din"))


def _expense_rows(db, user_id, period, category=None, counterparty=None, direction="debit"):
    stmt = select(Transaction).where(Transaction.user_id == user_id, Transaction.direction == direction,
                                     Transaction.category != "Self Transfer")
    if period:
        stmt = stmt.where(Transaction.txn_date >= period["start"], Transaction.txn_date <= period["end"])
    if category:
        stmt = stmt.where(Transaction.category == category)
    if counterparty:
        stmt = stmt.where(Transaction.counterparty == counterparty)
    return db.scalars(stmt).all()


def answer(question: str, db: Session, user_id: int = 1, today: date | None = None) -> dict:
    today = today or date.today()
    lang = detect_language(question)
    intent, conf = classify(question)
    known = [c for (c,) in db.execute(select(Transaction.counterparty).where(
        Transaction.user_id == user_id).distinct()) if c]
    counterparty = extract_counterparty(question, known)
    category = None if counterparty else extract_category(question)
    period = extract_period(question, today)
    this_month = dict(zip(("start", "end"), _month(today.year, today.month)), label="this month")
    ur = lang == "ur"
    out = {"intent": intent, "confidence": round(conf, 3), "language": lang, "category": category,
           "counterparty": counterparty, "period": period, "data": None}

    def reply(text, data=None, period_used=None):
        out.update(answer=text, data=data)
        if period_used is not None:
            out["period"] = period_used
        return out

    if conf < MIN_CONFIDENCE:
        return reply("Mujhe yaqeen nahi ke sawal theek samjha (sirf {:.0%}). Doosre alfaaz mein poochhein, misal: "
                     "\"is mahine khane par kitna kharch hua?\"".format(conf) if ur else
                     "I'm not sure I understood (only {:.0%} confident), so I won't guess. Try rephrasing, e.g. "
                     "\"How much did I spend on food this month?\"".format(conf))

    understood = {"spending_total": ("spending", "kharch"), "income_total": ("money received", "aamdan"),
                  "category_breakdown": ("spending by category", "category ka kharch"),
                  "top_payees": ("who you paid most", "kis ko sab se zyada diya"),
                  "recent_transactions": ("recent transactions", "aakhri transactions"),
                  "compare_months": ("month comparison", "mahinon ka muqabla"),
                  "last_balance": ("balance", "balance"), "extreme_transaction": ("largest/smallest payment", "sab se bari/chhoti payment")}
    _reply = reply

    def reply(text, data=None, period_used=None):          # noqa: F811
        if conf < UNSURE_BELOW and intent in understood:
            en, u = understood[intent]
            text = (f"Mera khayal hai aap {u} poochh rahe hain. " if ur else
                    f"I think you're asking about {en}. ") + text
        return _reply(text, data, period_used)

    # When the question names no period we use this month - and SAY so.
    def note_default(text):
        if period is None:
            text += (" (Sawal mein din ya mahina nahi tha, is liye is mahine ka hisaab diya.)" if ur else
                     " (No date in your question, so this month was used.)")
        return text

    if intent == "help":
        return reply(
            "Main aap ke save kiye hue transactions se jawab deta hoon. Misal: \"is mahine kitna kharch hua?\", "
            "\"pichle mahine kitne paise aaye?\", \"sab se zyada kis ko paise diye?\", \"meri aakhri 5 transactions\", "
            "\"mera balance kitna hai?\"" if ur else
            "I answer from your saved transactions. Try: \"How much did I spend this month?\", "
            "\"How much did I receive last month?\", \"Who did I pay the most?\", \"Show my last 5 transactions\", "
            "\"What is my balance?\"")

    if intent == "out_of_scope":
        return reply("Main sirf aap ke record kiye hue lena dena ke baare mein jawab de sakta hoon. "
                     "Investment ya maali mashwara main nahi deta." if ur else
                     "I can only answer questions about your recorded transactions. "
                     "I don't give investment or financial advice.")

    if intent in ("spending_total", "income_total"):
        p = period or this_month
        direction = "debit" if intent == "spending_total" else "credit"
        rows = _expense_rows(db, user_id, p, category, counterparty, direction)
        total = sum(t.amount for t in rows)
        what = counterparty or category
        L = _label(p, lang)
        if intent == "spending_total":
            text = (f"{L.capitalize()} aap ne{(' ' + what + ' par') if what else ''} {rs(total)} kharch kiye "
                    f"({len(rows)} transaction{'' if len(rows) == 1 else 's'})." if ur else
                    f"You spent {rs(total)}{(' on ' + what) if what else ''} {L} ({len(rows)} transaction{'' if len(rows) == 1 else 's'}).")
        else:
            text = (f"{L.capitalize()} aap ko {rs(total)} mile ({len(rows)} transaction{'' if len(rows) == 1 else 's'})." if ur else
                    f"You received {rs(total)} {L} ({len(rows)} transaction{'' if len(rows) == 1 else 's'}).")
        return reply(note_default(text), {"total": round(total, 2), "count": len(rows),
                                          "transaction_ids": [t.id for t in rows]}, p)

    if intent == "category_breakdown":
        p = period or this_month
        s = reports.summary(db, user_id, p["start"], p["end"])
        if not s["by_category"]:
            return reply(f"{_label(p, lang).capitalize()} koi kharch nahi mila." if ur else f"No spending found {p['label']}.", s, p)
        top = ", ".join(f"{c['category']} {rs(c['amount'])} ({c['share']:.0%})" for c in s["by_category"][:3])
        spent_in = {c["category"] for c in s["by_category"]}
        none = [c for c in EXPENSE_CATEGORIES if c not in spent_in]
        text = (f"{_label(p, lang).capitalize()} kul kharch {rs(s['expense'])}. Sab se zyada: {top}." if ur else
                f"{p['label'].capitalize()} you spent {rs(s['expense'])} in total. Biggest: {top}.")
        if none:
            text += (f" In mein koi kharch nahi: {', '.join(none)}." if ur else f" Nothing spent on: {', '.join(none)}.")
        return reply(note_default(text), {"expense": s["expense"], "by_category": s["by_category"],
                                          "no_spending": none}, p)

    if intent == "top_payees":
        p = period or this_month
        s = reports.summary(db, user_id, p["start"], p["end"])
        if not s["top_counterparties"]:
            return reply("Is muddat mein koi payment nahi mili." if ur else f"No payments found {p['label']}.", s, p)
        top = ", ".join(f"{c['counterparty']} {rs(c['amount'])}" for c in s["top_counterparties"][:3])
        return reply(note_default(f"{_label(p, lang).capitalize()} sab se zyada paise: {top}." if ur else
                                  f"{p['label'].capitalize()} you paid most to: {top}."),
                     {"top_counterparties": s["top_counterparties"]}, p)

    if intent == "recent_transactions":
        stmt = select(Transaction).where(Transaction.user_id == user_id)
        if period:
            stmt = stmt.where(Transaction.txn_date >= period["start"], Transaction.txn_date <= period["end"])
        if category:
            stmt = stmt.where(Transaction.category == category)
        if counterparty:
            stmt = stmt.where(Transaction.counterparty == counterparty)
        rows = db.scalars(stmt.order_by(Transaction.txn_date.desc().nulls_last(), Transaction.txn_time.desc().nulls_last(),
                                        Transaction.id.desc()).limit(extract_limit(question))).all()
        if not rows:
            return reply("Koi transaction nahi mili." if ur else "No matching transactions found.")
        items = [{"id": t.id, "date": str(t.txn_date), "amount": t.amount, "direction": t.direction,
                  "counterparty": t.counterparty or t.note, "category": t.category} for t in rows]
        lines = "; ".join(f"{i['date']} {'+' if i['direction'] == 'credit' else '-'}{rs(i['amount'])} "
                          f"{i['counterparty'] or ''} ({i['category']})" for i in items)
        return reply((f"Aakhri {len(items)} transactions: " if ur else f"Your last {len(items)} transactions: ") + lines,
                     {"transactions": items})

    if intent == "compare_months":
        o = reports.overview(db, user_id, today)
        cur, prev = o["this_month"]["expense"], o["last_month"]["expense"]
        if prev == 0:
            text = (f"Is mahine {rs(cur)} kharch hue. Pichle mahine ka koi record nahi, is liye muqabla nahi ho sakta." if ur else
                    f"This month you spent {rs(cur)}. There is no spending recorded last month to compare with.")
        else:
            ch = (cur - prev) / prev
            if ur:
                text = (f"Is mahine {rs(cur)}, pichle mahine {rs(prev)}: kharcha {abs(ch):.0%} "
                        f"{'zyada' if ch > 0 else 'kam'} hai.")
            else:
                text = (f"This month {rs(cur)} vs last month {rs(prev)}: you are spending {abs(ch):.0%} "
                        f"{'more' if ch > 0 else 'less'}.")
            if today.day < 28:
                text += (f" (Is mahine ke abhi sirf {today.day} din guzre hain.)" if ur else
                         f" (Note: only {today.day} days of this month have passed.)")
        return reply(text, {"this_month": cur, "last_month": prev, "change": o["expense_change"]})

    if intent == "extreme_transaction":
        smallest = bool(re.search(SMALLEST_WORDS, squeeze(question)))
        stmt = select(Transaction).where(Transaction.user_id == user_id, Transaction.direction == "debit",
                                         Transaction.category != "Self Transfer")
        if period:
            stmt = stmt.where(Transaction.txn_date >= period["start"], Transaction.txn_date <= period["end"])
        if category:
            stmt = stmt.where(Transaction.category == category)
        order = Transaction.amount.asc() if smallest else Transaction.amount.desc()
        t = db.scalars(stmt.order_by(order, Transaction.txn_date.desc().nulls_last()).limit(1)).first()
        if t is None:
            return reply("Koi payment nahi mili." if ur else "No payments found.")
        who = t.counterparty or t.note or t.category
        when = period["label"] if period else ("ab tak" if ur else "so far")
        if ur:
            text = (f"{'Sab se chhoti' if smallest else 'Sab se bari'} payment ({_label(period, lang) if period else 'ab tak'}): "
                    f"{rs(t.amount)} {who} ko, {t.txn_date} ({t.category}).")
        else:
            text = (f"Your {'smallest' if smallest else 'largest'} payment {when}: {rs(t.amount)} to {who} "
                    f"on {t.txn_date} ({t.category}).")
        return reply(text, {"transaction": {"id": t.id, "amount": t.amount, "date": str(t.txn_date),
                                            "counterparty": who, "category": t.category},
                            "order": "smallest" if smallest else "largest"})

    if intent == "last_balance":
        t = db.scalars(select(Transaction).where(Transaction.user_id == user_id, Transaction.balance.is_not(None))
                       .order_by(Transaction.txn_date.desc().nulls_last(), Transaction.txn_time.desc().nulls_last(), Transaction.id.desc())
                       .limit(1)).first()
        if t is None:
            return reply("Aap ke kisi SMS mein balance nahi likha tha." if ur else
                         "None of your saved SMS included a balance, so I can't tell.")
        return reply((f"Aakhri SMS ({t.txn_date}, {t.channel or 'account'}) ke mutabiq balance {rs(t.balance)} tha. "
                      "Ye sirf SMS se hai, bank ka live balance nahi." if ur else
                      f"The latest balance in your SMS ({t.txn_date}, {t.channel or 'account'}) was {rs(t.balance)}. "
                      "This comes from the SMS, not a live bank balance."),
                     {"balance": t.balance, "date": str(t.txn_date), "transaction_id": t.id})

    return reply("Sorry, I can't answer that yet.")
