"""
Login for the online version of the app (one owner, one password).

FINANCEAI_PASSWORD not set -> no login, as before (the app on your own laptop).
FINANCEAI_PASSWORD set     -> every /api address needs a login first.

After a correct password the browser gets a signed cookie that lasts 90 days.
JavaScript cannot read it, and it stops working if the password is changed.
"""
import base64
import hashlib
import hmac
import threading
import time
from functools import lru_cache

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from .config import LOGIN_REQUIRED, PASSWORD, SECRET

COOKIE = "financeai_session"
SESSION_DAYS = 90
MIN_PASSWORD_LENGTH = 10
MAX_FAILURES, FAILURE_WINDOW = 10, 15 * 60      # 10 wrong passwords in 15 minutes -> wait
OPEN_PATHS = {"/api/session", "/api/login"}     # reachable without a login

router = APIRouter(prefix="/api", tags=["login"])
_failures: list[float] = []
_lock = threading.Lock()


def check_settings():
    """Called at start. An online server must never run without a good password."""
    if LOGIN_REQUIRED and len(PASSWORD) < MIN_PASSWORD_LENGTH:
        raise RuntimeError(f"Set FINANCEAI_PASSWORD (at least {MIN_PASSWORD_LENGTH} characters) before going online.")


@lru_cache(maxsize=1)
def _key() -> bytes:
    """Signing key made from the password and the server secret (slow on purpose, so it is made once)."""
    return hashlib.scrypt(PASSWORD.encode(), salt=b"financeai:" + SECRET.encode(), n=2**14, r=8, p=1)


def _sign(expires: str) -> str:
    return base64.urlsafe_b64encode(hmac.new(_key(), expires.encode(), hashlib.sha256).digest()).decode().rstrip("=")


def make_token() -> str:
    expires = str(int(time.time()) + SESSION_DAYS * 86400)
    return f"{expires}.{_sign(expires)}"


def valid_token(token: str | None) -> bool:
    expires, _, signature = (token or "").partition(".")
    if not (expires.isascii() and expires.isdigit() and signature.isascii()):
        return False
    return hmac.compare_digest(signature, _sign(expires)) and int(expires) > time.time()


async def require_login(request: Request, call_next):
    """Runs before every request: /api addresses need the cookie."""
    path = request.scope["path"]
    if LOGIN_REQUIRED and path.startswith("/api") and path not in OPEN_PATHS \
            and not valid_token(request.cookies.get(COOKIE)):
        return JSONResponse({"detail": "Please log in"}, status_code=401)
    response = await call_next(request)
    if path.startswith("/api"):
        response.headers["Cache-Control"] = "no-store"      # money data is never kept in a browser cache
    return response


class LoginIn(BaseModel):
    password: str = Field(..., max_length=200)


@router.get("/session")
def session(request: Request):
    """Does this server need a login, and is this browser logged in? (Does not touch the database.)"""
    return {"login_required": LOGIN_REQUIRED,
            "logged_in": not LOGIN_REQUIRED or valid_token(request.cookies.get(COOKIE))}


@router.post("/login")
def login(body: LoginIn, response: Response):
    if not LOGIN_REQUIRED:
        return {"logged_in": True}
    with _lock:
        now = time.time()
        _failures[:] = [t for t in _failures if now - t < FAILURE_WINDOW]
        if len(_failures) >= MAX_FAILURES:
            raise HTTPException(429, "Too many wrong passwords. Please wait 15 minutes.")
        if not hmac.compare_digest(body.password.encode(), PASSWORD.encode()):
            _failures.append(now)
            raise HTTPException(403, "Wrong password")
        _failures.clear()
    response.set_cookie(COOKIE, make_token(), max_age=SESSION_DAYS * 86400,
                        httponly=True, secure=True, samesite="strict")
    return {"logged_in": True}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(COOKIE, httponly=True, secure=True, samesite="strict")
    return {"logged_in": False}
