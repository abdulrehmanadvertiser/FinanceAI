from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..database import get_db
from ..services.assistant import answer

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


class Question(BaseModel):
    question: str = Field(..., min_length=1, max_length=500, examples=["is mahine khane par kitna kharch hua?"])
    today: Optional[date] = Field(None, description="for testing: pretend today is this date")


@router.post("/ask")
def ask(body: Question, db: Session = Depends(get_db)):
    """Ask a question about your transactions (English or Roman Urdu).
    The answer is calculated from the database; 'data' shows the numbers used."""
    return answer(body.question, db, today=body.today)
