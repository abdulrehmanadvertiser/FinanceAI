"""
Saved assistant conversations (ChatGPT-style history).

Every question and its answer are written in ONE database transaction:
either both are saved or neither is - a chat can never contain a question
without its answer, or an answer without its question.
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..auth import current_user_id
from ..database import get_db
from ..models import ChatMessage, ChatSession
from ..services.assistant import answer

router = APIRouter(prefix="/api/chats", tags=["assistant"])


class AskIn(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)
    session_id: Optional[int] = Field(None, description="leave empty to start a new chat")


class RenameIn(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)


def _msg(m: ChatMessage) -> dict:
    return {"id": m.id, "role": m.role, "text": m.text, "meta": m.meta, "created_at": m.created_at}


def _session(s: ChatSession, count: Optional[int] = None) -> dict:
    d = {"id": s.id, "title": s.title, "created_at": s.created_at, "updated_at": s.updated_at}
    if count is not None:
        d["message_count"] = count
    return d


def _get(db: Session, session_id: int, user_id: int) -> ChatSession:
    s = db.get(ChatSession, session_id)
    if s is None or s.user_id != user_id:
        raise HTTPException(404, "Chat not found")
    return s


@router.get("")
def list_chats(user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    """All saved chats, newest activity first."""
    counts = dict(db.execute(select(ChatMessage.session_id, func.count()).group_by(ChatMessage.session_id)).all())
    chats = db.scalars(select(ChatSession).where(ChatSession.user_id == user_id)
                       .order_by(ChatSession.updated_at.desc(), ChatSession.id.desc())).all()
    return [_session(s, counts.get(s.id, 0)) for s in chats]


@router.get("/{session_id}")
def get_chat(session_id: int, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    s = _get(db, session_id, user_id)
    return {**_session(s), "messages": [_msg(m) for m in s.messages]}


@router.post("/ask")
def ask(body: AskIn, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    """Ask the assistant and save the question + answer to a chat.
    Without session_id a new chat is created, titled with the question."""
    question = body.question.strip()
    result = jsonable_encoder(answer(question, db, user_id=user_id))       # computed first; read-only
    try:
        if body.session_id is None:
            s = ChatSession(user_id=user_id, title=question[:60] + ("…" if len(question) > 60 else ""))
            db.add(s)
            db.flush()                                    # gives s.id, still inside the transaction
        else:
            s = _get(db, body.session_id, user_id)
        q = ChatMessage(session_id=s.id, role="user", text=question)
        a = ChatMessage(session_id=s.id, role="assistant", text=result["answer"], meta=result)
        db.add_all([q, a])
        s.updated_at = func.now()                         # database clock, same as created_at
        db.commit()                                       # ONE commit: all or nothing
    except HTTPException:
        raise
    except Exception:
        db.rollback()
        raise HTTPException(500, "Could not save the chat. Nothing was changed - please try again.")
    db.refresh(s)
    return {"session": _session(s), "question": _msg(q), "answer": _msg(a)}


@router.patch("/{session_id}")
def rename(session_id: int, body: RenameIn, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    s = _get(db, session_id, user_id)
    s.title = body.title.strip()
    db.commit()
    return _session(s)


@router.delete("/{session_id}", status_code=204)
def delete(session_id: int, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    db.delete(_get(db, session_id, user_id))                       # messages are deleted with it (cascade)
    db.commit()
    return Response(status_code=204)
