"""
Tests for the online version: login, export, database address.
Run from the project root:   python -m pytest backend/tests -q
"""
import time

import pytest
from fastapi.testclient import TestClient

from test_api import app      # same temporary database, never your real one
from app import auth
from app.config import postgres_url

PASSWORD = "a-long-test-password"


@pytest.fixture
def online(monkeypatch):
    """The app as it runs online: password set, https address."""
    monkeypatch.setattr(auth, "LOGIN_REQUIRED", True)
    monkeypatch.setattr(auth, "PASSWORD", PASSWORD)
    auth._key.cache_clear()
    auth._failures.clear()
    with TestClient(app, base_url="https://testserver") as c:
        yield c
    auth._key.cache_clear()
    auth._failures.clear()


def test_every_api_address_needs_a_login(online):
    paths = [p for p in app.openapi()["paths"] if p.startswith("/api") and p not in auth.OPEN_PATHS]
    assert len(paths) > 10
    for path in paths:
        assert online.get(path.replace("{txn_id}", "1").replace("{session_id}", "1")).status_code == 401, path
    assert online.post("/api/transactions/from-sms", json={"text": "Rs 100 paid"}).status_code == 401
    assert online.get("/%61pi/transactions").status_code == 401      # written differently, same address


def test_login_and_logout(online):
    assert online.get("/api/session").json() == {"login_required": True, "logged_in": False}
    assert online.post("/api/login", json={"password": "wrong"}).status_code == 403
    r = online.post("/api/login", json={"password": PASSWORD})
    assert r.status_code == 200
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=strict" in cookie
    r = online.get("/api/transactions")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    online.post("/api/logout")
    assert online.get("/api/transactions").status_code == 401


def test_false_expired_and_old_password_cookies_are_refused(online, monkeypatch):
    good = auth.make_token()
    assert auth.valid_token(good)
    expires, signature = good.split(".")
    past = str(int(time.time()) - 10)
    for bad in (None, "", ".", "abc", f"{int(expires) + 1}.{signature}", f"{expires}.x", f"{past}.{auth._sign(past)}", "é.é"):
        assert not auth.valid_token(bad), bad
    monkeypatch.setattr(auth, "PASSWORD", "another-long-password")
    auth._key.cache_clear()
    assert not auth.valid_token(good)


def test_guessing_is_stopped(online):
    for _ in range(auth.MAX_FAILURES):
        assert online.post("/api/login", json={"password": "guess"}).status_code == 403
    assert online.post("/api/login", json={"password": PASSWORD}).status_code == 429


def test_online_never_starts_without_a_good_password(monkeypatch):
    monkeypatch.setattr(auth, "LOGIN_REQUIRED", True)
    for weak in ("", "short"):
        monkeypatch.setattr(auth, "PASSWORD", weak)
        with pytest.raises(RuntimeError):
            auth.check_settings()


def test_laptop_version_has_no_login():
    with TestClient(app) as c:
        assert c.get("/api/session").json() == {"login_required": False, "logged_in": True}
        assert c.get("/api/transactions").status_code == 200


def test_export_has_every_table():
    with TestClient(app) as c:
        c.post("/api/transactions", json={"amount": 75, "direction": "debit", "txn_date": "2025-05-01",
                                          "category": "Food", "note": "export test"})
        r = c.get("/api/system/export")
        assert "attachment" in r.headers["content-disposition"]
        data = r.json()
        assert set(data) == {"users", "transactions", "chat_sessions", "chat_messages"}
        assert any(t["note"] == "export test" for t in data["transactions"])


def test_postgres_address():
    assert postgres_url("postgresql://u:p@h/db?sslmode=require") == "postgresql+psycopg://u:p@h/db?sslmode=require"
    assert postgres_url("postgres://u:p@h/db") == "postgresql+psycopg://u:p@h/db"
    assert postgres_url("sqlite:///x.db") == "sqlite:///x.db"
