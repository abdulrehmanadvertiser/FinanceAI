from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..auth import current_user_id
from ..database import get_db
from ..models import User
from ..schemas import MeIn, MeOut

router = APIRouter(prefix="/api/me", tags=["user"])


@router.get("", response_model=MeOut)
def get_me(user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    return db.get(User, user_id)


@router.put("", response_model=MeOut)
def set_me(body: MeIn, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    """Your name exactly as banks write it. Used to detect transfers to yourself."""
    user = db.get(User, user_id)
    user.name = body.name.strip()
    db.commit()
    return user
