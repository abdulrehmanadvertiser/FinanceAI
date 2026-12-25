"""
Financial summaries. All numbers are computed here with plain arithmetic on the
stored records (deterministic), never by a language model - so every figure on
the dashboard and every answer of the assistant can be checked.

Definitions used everywhere:
  expense = money OUT (debit),  excluding Self Transfer
  income  = money IN  (credit), excluding Self Transfer
  Self Transfers only move money between your own accounts, so they are
  reported separately and never counted as spending or earning.
"""
from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Transaction

SELF = "Self Transfer"


def _rows(db: Session, user_id: int, start: Optional[date], end: Optional[date]):
    stmt = select(Transaction).where(Transaction.user_id == user_id)
    if start:
        stmt = stmt.where(Transaction.txn_date >= start)
    if end:
        stmt = stmt.where(Transaction.txn_date <= end)
    return db.scalars(stmt).all()


def _kind(t: Transaction) -> str:
    if t.category == SELF:
        return "self"
    return "expense" if t.direction == "debit" else "income"


def summary(db: Session, user_id: int, start: Optional[date] = None, end: Optional[date] = None) -> dict:
    rows = _rows(db, user_id, start, end)
    totals = defaultdict(float)
    by_cat = defaultdict(lambda: {"amount": 0.0, "count": 0})
    by_party = defaultdict(lambda: {"amount": 0.0, "count": 0})
    for t in rows:
        k = _kind(t)
        totals[k] += t.amount
        if k == "expense":
            by_cat[t.category]["amount"] += t.amount
            by_cat[t.category]["count"] += 1
            if t.counterparty:
                by_party[t.counterparty]["amount"] += t.amount
                by_party[t.counterparty]["count"] += 1
    expense = round(totals["expense"], 2)
    cats = sorted(({"category": c, "amount": round(v["amount"], 2), "count": v["count"],
                    "share": round(v["amount"] / expense, 4) if expense else 0.0}
                   for c, v in by_cat.items()), key=lambda x: -x["amount"])
    parties = sorted(({"counterparty": p, "amount": round(v["amount"], 2), "count": v["count"]}
                      for p, v in by_party.items()), key=lambda x: -x["amount"])[:5]
    return {
        "start": start, "end": end, "transactions": len(rows),
        "income": round(totals["income"], 2), "expense": expense,
        "net": round(totals["income"] - totals["expense"], 2),
        "self_transfers": round(totals["self"], 2),
        "by_category": cats, "top_counterparties": parties,
    }


def _bucket(d: date, granularity: str) -> date:
    if granularity == "day":
        return d
    if granularity == "week":
        return d - timedelta(days=d.weekday())     # Monday of that week
    return d.replace(day=1)                          # month


def timeseries(db: Session, user_id: int, start: Optional[date], end: Optional[date],
               granularity: str = "day") -> list[dict]:
    """Income and expense per day / week / month (Python grouping, so it works
    the same on SQLite and PostgreSQL)."""
    buckets = defaultdict(lambda: {"income": 0.0, "expense": 0.0})
    for t in _rows(db, user_id, start, end):
        if t.txn_date is None:
            continue
        k = _kind(t)
        if k != "self":
            buckets[_bucket(t.txn_date, granularity)][k] += t.amount
    return [{"period": p, "income": round(v["income"], 2), "expense": round(v["expense"], 2)}
            for p, v in sorted(buckets.items())]


def month_bounds(day: date) -> tuple[date, date]:
    first = day.replace(day=1)
    nxt = (first + timedelta(days=32)).replace(day=1)
    return first, nxt - timedelta(days=1)


def overview(db: Session, user_id: int, ref: date) -> dict:
    """This month vs last month - the numbers at the top of the dashboard."""
    this_start, this_end = month_bounds(ref)
    last_start, last_end = month_bounds(this_start - timedelta(days=1))
    cur = summary(db, user_id, this_start, this_end)
    prev = summary(db, user_id, last_start, last_end)

    def change(a, b):
        return round((a - b) / b, 4) if b else None

    return {
        "this_month": cur, "last_month": prev,
        "expense_change": change(cur["expense"], prev["expense"]),
        "income_change": change(cur["income"], prev["income"]),
    }


BREAKDOWN_KINDS = {
    "spent": "Money you spent",
    "received": "Money you received",
    "self": "Between your own accounts",
    "transactions": "All transactions",
}


def _in_kind(t: Transaction, kind: str) -> bool:
    k = _kind(t)
    if kind == "spent":
        return k == "expense"
    if kind == "received":
        return k == "income"
    if kind == "self":
        return k == "self"
    return True                                    # transactions: everything


def _item(t: Transaction) -> dict:
    return {
        "id": t.id, "date": t.txn_date.isoformat() if t.txn_date else None,
        "time": t.txn_time.strftime("%H:%M") if t.txn_time else None,
        "amount": round(t.amount, 2), "direction": t.direction, "category": t.category,
        "counterparty": t.counterparty, "channel": t.channel, "note": t.note,
    }


def breakdown(db: Session, user_id: int, kind: str, group: str,
              start: Optional[date], end: Optional[date]) -> dict:
    """The transactions behind one dashboard tile, grouped by day, by month, or as one all-time group.
    Each group has its total, the count and the list of transactions (newest first)."""
    groups: dict = defaultdict(lambda: {"total": 0.0, "count": 0, "items": []})
    rows = sorted((t for t in _rows(db, user_id, start, end) if _in_kind(t, kind)),
                  key=lambda t: (t.txn_date or date.min, t.txn_time or datetime.min.time(), t.id), reverse=True)
    for t in rows:
        if group == "day":
            key = t.txn_date.isoformat() if t.txn_date else "unknown"
        elif group == "month":
            key = t.txn_date.strftime("%Y-%m") if t.txn_date else "unknown"
        else:
            key = "all"
        g = groups[key]
        g["total"] += t.amount
        g["count"] += 1
        g["items"].append(_item(t))
    ordered = sorted(groups.items(), key=lambda kv: kv[0], reverse=True)
    total = round(sum(g["total"] for g in groups.values()), 2)
    return {
        "kind": kind, "title": BREAKDOWN_KINDS.get(kind, kind), "group": group,
        "start": start, "end": end, "total": total, "count": len(rows),
        "groups": [{"key": k, "total": round(g["total"], 2), "count": g["count"], "items": g["items"]}
                   for k, g in ordered],
    }
