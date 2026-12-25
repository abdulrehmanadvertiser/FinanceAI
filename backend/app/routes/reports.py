from datetime import date
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..auth import current_user_id
from ..database import get_db
from ..services import reports

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/summary")
def summary(start: Optional[date] = None, end: Optional[date] = None,
            user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    """Totals for any date range: income, expense, net, spending by category,
    top people/shops you paid."""
    return reports.summary(db, user_id, start, end)


@router.get("/timeseries")
def timeseries(start: Optional[date] = None, end: Optional[date] = None,
               granularity: Literal["day", "week", "month"] = "day",
               user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    """Income and expense per day, week or month - for line/bar charts."""
    return reports.timeseries(db, user_id, start, end, granularity)


@router.get("/overview")
def overview(ref_date: Optional[date] = Query(None, description="any day of the month to show; default today"),
             user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    """This month vs last month."""
    return reports.overview(db, user_id, ref_date or date.today())


@router.get("/breakdown")
def breakdown(kind: Literal["spent", "received", "self", "transactions"] = Query(...),
              group: Literal["day", "month", "all"] = "day",
              start: Optional[date] = None, end: Optional[date] = None,
              user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    """The details behind a dashboard tile: every transaction, grouped by day, month or all time."""
    if start and end and start > end:
        raise HTTPException(422, "The start date is after the end date")
    return reports.breakdown(db, user_id, kind, group, start, end)
