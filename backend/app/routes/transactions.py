import uuid
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..auth import current_user_id
from ..config import CATEGORIES
from ..database import get_db
from ..models import Transaction, User
from ..schemas import (BulkResult, BulkSmsIn, ManualTransactionIn, SaveResult, SmsIn,
                       TransactionOut, TransactionUpdate)
from ..services.pipeline import dedupe_key, parse_message, to_date, to_time

router = APIRouter(prefix="/api/transactions", tags=["transactions"])


def _save_sms(text: str, db: Session, user_id: int) -> SaveResult:
    parsed = parse_message(text, db.get(User, user_id).name)
    if parsed["amount"] is None:
        return SaveResult(duplicate=False, error="No amount found in this message", text=text)
    for field, size in (("counterparty", 200), ("txn_ref", 40)):      # PostgreSQL enforces column sizes
        parsed[field] = parsed[field] and parsed[field][:size]
    key = dedupe_key(parsed)
    existing = db.scalar(select(Transaction).where(Transaction.user_id == user_id,
                                                   Transaction.dedupe_key == key))
    if existing:
        return SaveResult(duplicate=True, transaction=existing)
    txn = Transaction(
        user_id=user_id, amount=parsed["amount"], currency=parsed["currency"],
        direction=parsed["direction"], txn_date=to_date(parsed["date"]), txn_time=to_time(parsed["time"]),
        counterparty=parsed["counterparty"], counterparty_type=parsed["counterparty_type"],
        channel=parsed["channel"], fee=parsed["fee"], balance=parsed["balance"], txn_ref=parsed["txn_ref"],
        category=parsed["category"], category_confidence=parsed["category_confidence"],
        category_source=parsed["category_source"], source="sms", raw_text=parsed["raw_text"],
        dedupe_key=key,
    )
    db.add(txn)
    try:
        db.commit()
    except IntegrityError:          # two identical messages in the same request
        db.rollback()
        return SaveResult(duplicate=True, transaction=db.scalar(
            select(Transaction).where(Transaction.user_id == user_id, Transaction.dedupe_key == key)))
    db.refresh(txn)
    return SaveResult(duplicate=False, transaction=txn)


@router.post("/from-sms", response_model=SaveResult)
def create_from_sms(body: SmsIn, response: Response, user_id: int = Depends(current_user_id),
                    db: Session = Depends(get_db)):
    """Parse one SMS and save it. If the same transaction already exists,
    nothing new is saved and duplicate = true."""
    result = _save_sms(body.text, db, user_id)
    if result.error:
        raise HTTPException(422, result.error)
    response.status_code = status.HTTP_200_OK if result.duplicate else status.HTTP_201_CREATED
    return result


@router.post("/from-sms/bulk", response_model=BulkResult)
def create_from_sms_bulk(body: BulkSmsIn, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    """Paste many SMS at once (one per list item)."""
    results = [_save_sms(t, db, user_id) for t in body.texts if t.strip()]
    return BulkResult(
        saved=sum(1 for r in results if r.transaction and not r.duplicate),
        duplicates=sum(1 for r in results if r.duplicate),
        failed=sum(1 for r in results if r.error),
        results=results,
    )


@router.post("", response_model=TransactionOut, status_code=status.HTTP_201_CREATED)
def create_manual(body: ManualTransactionIn, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    """Add a transaction by hand (cash spending, etc.)."""
    if body.category not in CATEGORIES:
        raise HTTPException(422, f"Unknown category. Use one of: {', '.join(CATEGORIES)}")
    txn = Transaction(user_id=user_id, amount=body.amount, direction=body.direction,
                      txn_date=body.txn_date, txn_time=body.txn_time, category=body.category,
                      category_source="user", counterparty=body.counterparty, note=body.note,
                      source="manual", dedupe_key=f"manual:{uuid.uuid4().hex}")
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


@router.get("", response_model=list[TransactionOut])
def list_transactions(
    start: Optional[date] = None, end: Optional[date] = None,
    category: Optional[str] = None, direction: Optional[str] = None,
    q: Optional[str] = Query(None, description="search in counterparty, note and SMS text"),
    limit: int = Query(200, le=1000), offset: int = 0,
    user_id: int = Depends(current_user_id), db: Session = Depends(get_db),
):
    stmt = select(Transaction).where(Transaction.user_id == user_id)
    if start:
        stmt = stmt.where(Transaction.txn_date >= start)
    if end:
        stmt = stmt.where(Transaction.txn_date <= end)
    if category:
        stmt = stmt.where(Transaction.category == category)
    if direction:
        stmt = stmt.where(Transaction.direction == direction)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Transaction.counterparty.ilike(like), Transaction.note.ilike(like),
                              Transaction.raw_text.ilike(like)))
    stmt = stmt.order_by(Transaction.txn_date.desc().nulls_last(), Transaction.txn_time.desc().nulls_last(), Transaction.id.desc())
    return db.scalars(stmt.offset(offset).limit(limit)).all()


def _get(txn_id: int, db: Session, user_id: int) -> Transaction:
    txn = db.get(Transaction, txn_id)
    if txn is None or txn.user_id != user_id:
        raise HTTPException(404, "Transaction not found")
    return txn


@router.get("/{txn_id}", response_model=TransactionOut)
def get_transaction(txn_id: int, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    return _get(txn_id, db, user_id)


@router.patch("/{txn_id}", response_model=TransactionOut)
def update_transaction(txn_id: int, body: TransactionUpdate, user_id: int = Depends(current_user_id),
                       db: Session = Depends(get_db)):
    """Fix a wrong category or add a note. User corrections are marked
    category_source = 'user' (useful later as new training data)."""
    txn = _get(txn_id, db, user_id)
    if body.category is not None:
        if body.category not in CATEGORIES:
            raise HTTPException(422, f"Unknown category. Use one of: {', '.join(CATEGORIES)}")
        txn.category, txn.category_source = body.category, "user"
    if body.counterparty is not None:
        txn.counterparty = body.counterparty
    if body.note is not None:
        txn.note = body.note
    db.commit()
    db.refresh(txn)
    return txn


@router.delete("/{txn_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(txn_id: int, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    db.delete(_get(txn_id, db, user_id))
    db.commit()

