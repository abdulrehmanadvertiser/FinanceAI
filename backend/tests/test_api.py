"""
API tests. They use a temporary SQLite file, never your real database.

Run from the project root:   python -m pytest backend/tests -q
"""
import os
import sys
import tempfile
from pathlib import Path

DB_FILE = Path(tempfile.mkdtemp()) / "test.db"
os.environ["FINANCEAI_DATABASE_URL"] = f"sqlite:///{DB_FILE.as_posix()}"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

JC_QR = ("Rs 100.00 paid to DOST Shop, Till ID: 984774007 on 08/12/2026 at 19:36:50. "
         "Fee 0.00, TID: 412870150287 via QR Code.")
JC_SELF = ("Rs 450.00 sent to AHMED RAZA, A/C:  PK36ABCD0000001234567788 on 10/12/2026 at 11:32:54. "
           "Fee: Rs 0.00,  TID:412870279350 via IBFT")
MEEZAN_IN = ("PKR 200,000.00 received from M.YOUSAF AC# xxxPYMT PK21ABPA00377 as RAAST payment to your "
             "AC# 0112004821 of MEEZAN BANK LIMITED on 10-Dec-2026 at 16:11")


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:          # "with" runs the startup code (creates tables)
        c.put("/api/me", json={"name": "A. RAZA, AHMED RAZA"})   # two spellings
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_parse_does_not_save(client):
    r = client.post("/api/messages/parse", json={"text": JC_QR})
    assert r.status_code == 200
    p = r.json()
    assert p["amount"] == 100.0 and p["date"] == "2026-12-08" and p["txn_ref"] == "412870150287"
    assert p["channel"] == "QR" and p["direction"] == "debit"
    assert client.get("/api/transactions").json() == []


def test_save_and_duplicate(client):
    r1 = client.post("/api/transactions/from-sms", json={"text": JC_QR})
    assert r1.status_code == 201 and r1.json()["duplicate"] is False
    r2 = client.post("/api/transactions/from-sms", json={"text": JC_QR})
    assert r2.status_code == 200 and r2.json()["duplicate"] is True
    assert len(client.get("/api/transactions").json()) == 1


def test_self_transfer_rule(client):
    r = client.post("/api/transactions/from-sms", json={"text": JC_SELF})
    assert r.json()["transaction"]["category"] == "Self Transfer"


def test_meezan_without_tid_dedupes_by_text(client):
    body = {"texts": [MEEZAN_IN, MEEZAN_IN]}
    r = client.post("/api/transactions/from-sms/bulk", json=body).json()
    assert r["saved"] == 1 and r["duplicates"] == 1
    t = r["results"][0]["transaction"]
    assert t["direction"] == "credit" and t["amount"] == 200000.0 and t["channel"] == "RAAST"


def test_no_amount_is_rejected(client):
    r = client.post("/api/transactions/from-sms", json={"text": "Your OTP code is 1234. Do not share."})
    assert r.status_code == 422


def test_manual_update_filter_delete(client):
    r = client.post("/api/transactions", json={"amount": 250, "direction": "debit",
                                               "txn_date": "2026-12-01", "category": "Food",
                                               "note": "chai"})
    assert r.status_code == 201
    tid = r.json()["id"]
    r = client.patch(f"/api/transactions/{tid}", json={"category": "Shopping"})
    assert r.json()["category"] == "Shopping" and r.json()["category_source"] == "user"
    assert client.patch(f"/api/transactions/{tid}", json={"category": "Nonsense"}).status_code == 422
    found = client.get("/api/transactions", params={"q": "chai"}).json()
    assert [t["id"] for t in found] == [tid]
    assert client.delete(f"/api/transactions/{tid}").status_code == 204
    assert client.get(f"/api/transactions/{tid}").status_code == 404


def test_reports(client):
    # isolated month (Jan 2026) so earlier tests do not affect the numbers
    def add(amount, direction, day, category):
        r = client.post("/api/transactions", json={"amount": amount, "direction": direction,
                                                   "txn_date": day, "category": category})
        assert r.status_code == 201
    add(1000, "debit", "2026-01-05", "Food")
    add(500, "debit", "2026-01-06", "Food")
    add(2000, "debit", "2026-01-12", "Transportation")
    add(50000, "credit", "2026-01-01", "Income")
    add(3000, "debit", "2026-01-15", "Self Transfer")      # must NOT count as expense

    s = client.get("/api/reports/summary", params={"start": "2026-01-01", "end": "2026-01-31"}).json()
    assert s["expense"] == 3500 and s["income"] == 50000 and s["net"] == 46500
    assert s["self_transfers"] == 3000
    assert s["by_category"][0] == {"category": "Transportation", "amount": 2000, "count": 1, "share": 0.5714}

    ts = client.get("/api/reports/timeseries", params={"start": "2026-01-01", "end": "2026-01-31",
                                                       "granularity": "week"}).json()
    assert [w["period"] for w in ts] == ["2025-12-29", "2026-01-05", "2026-01-12"]
    assert ts[1]["expense"] == 1500

    o = client.get("/api/reports/overview", params={"ref_date": "2026-01-20"}).json()
    assert o["this_month"]["expense"] == 3500 and o["last_month"]["expense"] == 0
    assert o["expense_change"] is None          # no data last month -> no % change


def test_self_transfer_name_matching():
    from app.nlp.categorizer import is_self_transfer
    msg = "PKR 5,000.00 sent to ABDUL AZIZ JAZZ-xxxCASH from your A/C xxx4821 on 05-Dec-2026"
    assert not is_self_transfer(msg, "ABDUL")                      # one word: ignored
    assert not is_self_transfer(msg, "ABDUL REHMAN")
    assert is_self_transfer(msg.replace("ABDUL AZIZ", "ABDUL REHMAN"), "abdur rehman, Abdul  Rehman")
    assert not is_self_transfer("Rs 100 sent to ABDUL REHMANI", "ABDUL REHMAN")   # whole words only


def test_assistant(client):
    from app.services.assistant import _intent_model
    if _intent_model() is None:
        pytest.skip("intent model not trained yet (python ml/training/train_intent_clf.py)")
    # Feb 2026 is used only by this test
    for amount, cat, day, d in [(400, "Food", "2026-02-03", "debit"), (600, "Food", "2026-02-10", "debit"),
                                (1500, "Transportation", "2026-02-11", "debit"), (30000, "Income", "2026-02-01", "credit")]:
        client.post("/api/transactions", json={"amount": amount, "direction": d, "txn_date": day, "category": cat})
    ask = lambda q: client.post("/api/assistant/ask", json={"question": q, "today": "2026-02-20"}).json()

    r = ask("is mahine khane par kitna kharch hua")
    assert r["intent"] == "spending_total" and r["language"] == "ur" and r["category"] == "Food"
    assert r["data"]["total"] == 1000 and "Rs 1,000" in r["answer"]

    r = ask("How much did I spend this month?")
    assert r["data"]["total"] == 2500 and r["language"] == "en"

    r = ask("how much did I receive this month")
    assert r["intent"] == "income_total" and r["data"]["total"] == 30000

    r = ask("should i buy bitcoin")
    assert r["intent"] == "out_of_scope" and r["data"] is None


def extract_period_label(q):
    from datetime import date
    from app.nlp.query_parser import extract_period
    p = extract_period(q, date(2026, 3, 10))
    return p and p["label"]


def test_assistant_spelling_and_extremes(client):
    from app.services.assistant import _intent_model
    if _intent_model() is None:
        pytest.skip("intent model not trained yet")
    for amount, day in [(700, "2026-03-09"), (90, "2026-03-10"), (5000, "2026-03-10")]:
        client.post("/api/transactions", json={"amount": amount, "direction": "debit", "txn_date": day, "category": "Food"})
    ask = lambda q: client.post("/api/assistant/ask", json={"question": q, "today": "2026-03-10"}).json()

    r = ask("AJ KITNA KHARACH HOAA?")             # aaj spelled 'aj', kharch spelled 'kharach'
    assert r["language"] == "ur" and r["period"]["label"] == "today" and r["data"]["total"] == 5090
    r = ask("KLL KI DATE MN KITNA KHARCH HOA?")    # kal spelled 'kll'
    assert r["period"]["label"] == "yesterday" and r["data"]["total"] == 700
    r = ask("what was my largest payment this month")
    assert r["intent"] == "extreme_transaction" and r["data"]["transaction"]["amount"] == 5000
    r = ask("sab se chhoti payment is mahine")
    assert r["data"]["order"] == "smallest" and r["data"]["transaction"]["amount"] == 90
    r = ask("what is the smallest transaction i made this month?")      # bug found by the user
    assert r["data"]["order"] == "smallest" and r["data"]["transaction"]["amount"] == 90
    r = ask("lasst 7 days mn kitna khrach hoa")                          # 'lasst' typo
    assert r["period"]["label"] == "last 7 days"
    assert extract_period_label("mujhy 7 days ki tafseel btao") == "last 7 days"   # no 'last' at all
