from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..schemas import ParsedSms, SmsIn
from ..services.pipeline import parse_message

router = APIRouter(prefix="/api/messages", tags=["nlp"])


@router.post("/parse", response_model=ParsedSms)
def parse(body: SmsIn, db: Session = Depends(get_db)):
    """Run the NLP pipeline on one SMS and show the result. Nothing is saved."""
    return parse_message(body.text, db.get(User, 1).name)
