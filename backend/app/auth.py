"""
Login for the online version of the app. Every person has their own account.

Local (your laptop, FINANCEAI_ONLINE not set): no login, everything belongs to user 1 - as before.

Online (FINANCEAI_ONLINE is set in the Dockerfile):
  1. the person types their email  -> a 6-digit code is emailed (valid 10 minutes)
  2. the person types the code     -> a signed cookie (90 days) says which user they are
Every /api address except these login steps needs that cookie, and each user only sees their own data.
"""
import hashlib
import hmac
import re
import secrets
import time
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import config
from .config import LOGIN_REQUIRED, OWNER_EMAIL, SECRET
from .database import get_db
from .models import LoginCode, User
from .services import mailer

COOKIE = "financeai_session"
SESSION_DAYS = 90
CODE_MINUTES = 10
CODE_RESEND_SECONDS = 60          # one new code per email per minute
CODE_MAX_ATTEMPTS = 5             # wrong codes allowed before a new code is needed
MIN_SECRET_LENGTH = 32
OPEN_PATHS = {"/api/session", "/api/login/request", "/api/login/verify"}   # reachable without a login
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,189}\.[^@\s]{2,}$")

router = APIRouter(prefix="/api", tags=["login"])


def check_settings():
    """Called at start. An online server must never run with a weak secret or without a way to send codes."""
    if not LOGIN_REQUIRED:
        return
    if len(SECRET) < MIN_SECRET_LENGTH:
        raise RuntimeError(f"Set FINANCEAI_SECRET (at least {MIN_SECRET_LENGTH} characters) before going online.")
    if not OWNER_EMAIL:
        raise RuntimeError("Set FINANCEAI_OWNER_EMAIL: the email that owns the existing data.")
    if not config.SMTP_HOST and not config.PRINT_LOGIN_CODES:
        raise RuntimeError("Set FINANCEAI_SMTP_HOST (and the SMTP user, password, from) so login codes can be emailed.")


def _key() -> bytes:
    return hashlib.sha256(b"financeai-session:" + SECRET.encode()).digest()


def make_token(user_id: int) -> str:
    body = f"{user_id}.{int(time.time()) + SESSION_DAYS * 86400}"
    return f"{body}.{hmac.new(_key(), body.encode(), hashlib.sha256).hexdigest()}"


def user_from_token(token: str | None) -> int | None:
    parts = (token or "").split(".")
    if len(parts) != 3 or not all(p.isascii() and p.isdigit() for p in parts[:2]):
        return None
    body = f"{parts[0]}.{parts[1]}"
    if not hmac.compare_digest(parts[2], hmac.new(_key(), body.encode(), hashlib.sha256).hexdigest()):
        return None
    if int(parts[1]) <= time.time():
        return None
    return int(parts[0])


def current_user_id(request: Request) -> int:
    """The user this request belongs to. Local laptop: always user 1."""
    if not LOGIN_REQUIRED:
        return 1
    user_id = user_from_token(request.cookies.get(COOKIE))
    if user_id is None:
        raise HTTPException(401, "Please log in")
    return user_id


async def require_login(request: Request, call_next):
    """Runs before every request: /api addresses need the cookie."""
    path = request.scope["path"]
    if LOGIN_REQUIRED and path.startswith("/api") and path not in OPEN_PATHS \
            and user_from_token(request.cookies.get(COOKIE)) is None:
        return JSONResponse({"detail": "Please log in"}, status_code=401)
    response = await call_next(request)
    if path.startswith("/api"):
        response.headers["Cache-Control"] = "no-store"      # money data is never kept in a browser cache
    return response


def _code_hash(email: str, code: str) -> str:
    return hmac.new(_key(), f"{email}:{code}".encode(), hashlib.sha256).hexdigest()


def _clean_email(raw: str) -> str:
    email = raw.strip().lower()
    if len(email) > 254 or not EMAIL_RE.match(email):
        raise HTTPException(422, "Please type a valid email address")
    return email


def _user_for_email(db: Session, email: str) -> User:
    """The owner's email gets the old data (user 1). Every other email gets its own empty account."""
    if email == OWNER_EMAIL:
        user = db.get(User, 1)
        if user is None:
            user = User(id=1, name="", email=email)
            db.add(user)
        elif not user.email:
            user.email = email
        db.commit()
        return user
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email, name="")
        db.add(user)
        db.commit()
    return user


class EmailIn(BaseModel):
    email: str = Field(..., max_length=254)


class VerifyIn(BaseModel):
    email: str = Field(..., max_length=254)
    code: str = Field(..., min_length=6, max_length=6, pattern=r"^\d{6}$")


@router.get("/session")
def session(request: Request):
    """Does this server need a login, and who is logged in? (Does not touch the database.)"""
    user_id = user_from_token(request.cookies.get(COOKIE)) if LOGIN_REQUIRED else 1
    return {"login_required": LOGIN_REQUIRED,
            "logged_in": not LOGIN_REQUIRED or user_id is not None,
            "user_id": user_id}


@router.post("/login/request")
def request_code(body: EmailIn, db: Session = Depends(get_db)):
    """Email a new 6-digit code to this address."""
    if not LOGIN_REQUIRED:
        return {"sent": False, "detail": "No login is needed on this computer"}
    email = _clean_email(body.email)
    now = datetime.now()
    last = db.scalar(select(LoginCode).where(LoginCode.email == email).order_by(LoginCode.created_at.desc()))
    if last and (now - last.created_at).total_seconds() < CODE_RESEND_SECONDS:
        raise HTTPException(429, f"Please wait {CODE_RESEND_SECONDS} seconds before asking for a new code")
    code = f"{secrets.randbelow(1_000_000):06d}"
    db.execute(delete(LoginCode).where(LoginCode.email == email))
    db.add(LoginCode(email=email, code_hash=_code_hash(email, code),
                     expires_at=now + timedelta(minutes=CODE_MINUTES), attempts=0, created_at=now))
    db.commit()
    mailer.send_login_code(email, code)           # raises a clear error if email is not set up
    return {"sent": True, "minutes_valid": CODE_MINUTES}


@router.post("/login/verify")
def verify_code(body: VerifyIn, response: Response, db: Session = Depends(get_db)):
    """Check the code. On success the browser gets the login cookie."""
    if not LOGIN_REQUIRED:
        return {"logged_in": True, "user_id": 1}
    email = _clean_email(body.email)
    row = db.scalar(select(LoginCode).where(LoginCode.email == email).order_by(LoginCode.created_at.desc()))
    if row is None or row.expires_at < datetime.now():
        raise HTTPException(400, "This code has expired. Please ask for a new one.")
    if row.attempts >= CODE_MAX_ATTEMPTS:
        raise HTTPException(429, "Too many wrong codes. Please ask for a new one.")
    if not hmac.compare_digest(row.code_hash, _code_hash(email, body.code)):
        row.attempts += 1
        db.commit()
        raise HTTPException(403, "Wrong code")
    db.execute(delete(LoginCode).where(LoginCode.email == email))
    user = _user_for_email(db, email)
    db.commit()
    response.set_cookie(COOKIE, make_token(user.id), max_age=SESSION_DAYS * 86400,
                        httponly=True, secure=True, samesite="strict")
    return {"logged_in": True, "user_id": user.id}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(COOKIE, httponly=True, secure=True, samesite="strict")
    return {"logged_in": False}
