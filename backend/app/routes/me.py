from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..schemas import MeIn, MeOut

router = APIRouter(prefix="/api/me", tags=["user"])


@router.get("", response_model=MeOut)
def get_me(db: Session = Depends(get_db)):
    return db.get(User, 1)


@router.put("", response_model=MeOut)
def set_me(body: MeIn, db: Session = Depends(get_db)):
    """Your name exactly as banks write it. Used to detect transfers to yourself."""
    user = db.get(User, 1)
    user.name = body.name.strip()
    db.commit()
    return user
