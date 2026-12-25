"""
Tests for the online version: email login, separate accounts, database address.
Run from the project root:   python -m pytest backend/tests -q
"""
import time

import pytest
from fastapi.testclient import TestClient

from test_api import app      # same temporary database, never your real one
from app import auth
from app.config import postgres_url

OWNER = "owner@example.com"
FRIEND = "friend@example.com"
SECRET = "s" * 40
SENT = {}                      # email -> the code that was "sent"


@pytest.fixture
def online(monkeypatch):
    """The app as it runs online: email login, https address, codes captured instead of emailed."""
    monkeypatch.setattr(auth, "LOGIN_REQUIRED", True)
    monkeypatch.setattr(auth, "OWNER_EMAIL", OWNER)
    monkeypatch.setattr(auth, "SECRET", SECRET)
    monkeypatch.setattr(auth, "CODE_RESEND_SECONDS", 0)
    monkeypatch.setattr(auth.config, "SMTP_HOST", "smtp.example.com")     # the startup check needs a mail server
    monkeypatch.setattr(auth.mailer, "send_login_code", lambda email, code: SENT.__setitem__(email, code))
    SENT.clear()
    with TestClient(app, base_url="https://testserver") as c:
        yield c


def login(client, email):
    assert client.post("/api/login/request", json={"email": email}).status_code == 200
    r = client.post("/api/login/verify", json={"email": email, "code": SENT[email]})
    assert r.status_code == 200, r.text
    return r


def test_every_api_address_needs_a_login(online):
    paths = [p for p in app.openapi()["paths"] if p.startswith("/api") and p not in auth.OPEN_PATHS]
    assert len(paths) > 10
    for path in paths:
        assert online.get(path.replace("{txn_id}", "1").replace("{session_id}", "1")).status_code == 401, path
    assert online.post("/api/transactions/from-sms", json={"text": "Rs 100 paid"}).status_code == 401
    assert online.get("/%61pi/transactions").status_code == 401      # written differently, same address


def test_login_with_emailed_code(online):
    assert online.get("/api/session").json() == {"login_required": True, "logged_in": False, "user_id": None}
    online.post("/api/login/request", json={"email": OWNER})
    assert online.post("/api/login/verify", json={"email": OWNER, "code": "000000"}).status_code in (400, 403)
    wrong = "000000" if SENT[OWNER] != "000000" else "111111"
    assert online.post("/api/login/verify", json={"email": OWNER, "code": wrong}).status_code == 403
    r = online.post("/api/login/verify", json={"email": OWNER, "code": SENT[OWNER]})
    assert r.status_code == 200
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=strict" in cookie
    r = online.get("/api/transactions")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    assert online.get("/api/session").json()["logged_in"] is True
    online.post("/api/logout")
    assert online.get("/api/transactions").status_code == 401


def test_a_code_works_only_once_and_expires(online, monkeypatch):
    login(online, OWNER)
    online.post("/api/logout")
    assert online.post("/api/login/verify", json={"email": OWNER, "code": SENT[OWNER]}).status_code == 400
    online.post("/api/login/request", json={"email": FRIEND})
    monkeypatch.setattr(auth, "CODE_MINUTES", -1)          # every new code is already expired
    online.post("/api/login/request", json={"email": FRIEND})
    assert online.post("/api/login/verify", json={"email": FRIEND, "code": SENT[FRIEND]}).status_code == 400


def test_too_many_wrong_codes_need_a_new_code(online):
    online.post("/api/login/request", json={"email": FRIEND})
    wrong = "000000" if SENT[FRIEND] != "000000" else "111111"
    for _ in range(auth.CODE_MAX_ATTEMPTS):
        assert online.post("/api/login/verify", json={"email": FRIEND, "code": wrong}).status_code == 403
    assert online.post("/api/login/verify", json={"email": FRIEND, "code": SENT[FRIEND]}).status_code == 429


def test_each_person_has_their_own_account(online):
    login(online, OWNER)
    online.post("/api/transactions", json={"amount": 500, "direction": "debit", "txn_date": "2026-01-05",
                                           "category": "Food", "note": "owner only"})
    assert any(t["note"] == "owner only" for t in online.get("/api/transactions").json())
    online.post("/api/logout")

    r = login(online, FRIEND)
    assert r.json()["user_id"] != 1                       # a new account, not the owner's
    assert online.get("/api/transactions").json() == []   # starts empty
    assert online.get("/api/reports/summary").json()["transactions"] == 0
    online.post("/api/logout")

    login(online, OWNER)
    assert any(t["note"] == "owner only" for t in online.get("/api/transactions").json())


def test_tampered_or_old_cookies_are_refused(monkeypatch):
    monkeypatch.setattr(auth, "SECRET", SECRET)
    good = auth.make_token(7)
    assert auth.user_from_token(good) == 7
    user, expires, signature = good.split(".")
    past = str(int(time.time()) - 10)
    past_token = f"7.{past}.{auth.hmac.new(auth._key(), f'7.{past}'.encode(), auth.hashlib.sha256).hexdigest()}"
    for bad in (None, "", ".", "7.1", f"8.{expires}.{signature}", f"{user}.{int(expires) + 1}.{signature}",
                past_token, "é.é.é", f"{user}.{expires}.x"):
        assert auth.user_from_token(bad) is None, bad
    monkeypatch.setattr(auth, "SECRET", "another-secret-" + "x" * 30)
    assert auth.user_from_token(good) is None              # changing the secret signs everyone out


def test_online_never_starts_without_settings(monkeypatch):
    monkeypatch.setattr(auth, "LOGIN_REQUIRED", True)
    monkeypatch.setattr(auth, "OWNER_EMAIL", OWNER)
    monkeypatch.setattr(auth, "SECRET", SECRET)
    monkeypatch.setattr(auth.config, "SMTP_HOST", "smtp.example.com")
    auth.check_settings()                                  # everything set: starts
    monkeypatch.setattr(auth, "SECRET", "short")
    with pytest.raises(RuntimeError):
        auth.check_settings()
    monkeypatch.setattr(auth, "SECRET", SECRET)
    monkeypatch.setattr(auth, "OWNER_EMAIL", "")
    with pytest.raises(RuntimeError):
        auth.check_settings()
    monkeypatch.setattr(auth, "OWNER_EMAIL", OWNER)
    monkeypatch.setattr(auth.config, "SMTP_HOST", "")
    monkeypatch.setattr(auth.config, "PRINT_LOGIN_CODES", False)
    with pytest.raises(RuntimeError):
        auth.check_settings()


def test_laptop_version_has_no_login():
    with TestClient(app) as c:
        assert c.get("/api/session").json() == {"login_required": False, "logged_in": True, "user_id": 1}
        assert c.get("/api/transactions").status_code == 200


def test_postgres_address():
    assert postgres_url("postgresql://u:p@h/db?sslmode=require") == "postgresql+psycopg://u:p@h/db?sslmode=require"
    assert postgres_url("postgres://u:p@h/db") == "postgresql+psycopg://u:p@h/db"
    assert postgres_url("sqlite:///x.db") == "sqlite:///x.db"
