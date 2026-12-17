from datetime import date
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..services import reports

router = APIRouter(prefix="/api/reports", tags=["reports"])
USER_ID = 1


@router.get("/summary")
def summary(start: Optional[date] = None, end: Optional[date] = None, db: Session = Depends(get_db)):
    """Totals for any date range: income, expense, net, spending by category,
    top people/shops you paid."""
    return reports.summary(db, USER_ID, start, end)


@router.get("/timeseries")
def timeseries(start: Optional[date] = None, end: Optional[date] = None,
               granularity: Literal["day", "week", "month"] = "day", db: Session = Depends(get_db)):
    """Income and expense per day, week or month - for line/bar charts."""
    return reports.timeseries(db, USER_ID, start, end, granularity)


@router.get("/overview")
def overview(ref_date: Optional[date] = Query(None, description="any day of the month to show; default today"),
             db: Session = Depends(get_db)):
    """This month vs last month."""
    return reports.overview(db, USER_ID, ref_date or date.today())
