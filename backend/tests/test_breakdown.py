"""Tile details: spent / received / own accounts / all, grouped by day, month or all time."""
from fastapi.testclient import TestClient

from test_api import app


def add(c, amount, direction, date, category, who="SHOP"):
    r = c.post("/api/transactions", json={"amount": amount, "direction": direction, "txn_date": date,
                                          "category": category, "counterparty": who, "note": "bd test"})
    assert r.status_code == 201, r.text


def test_breakdown_groups_and_totals():
    with TestClient(app) as c:
        add(c, 100, "debit", "2031-03-01", "Food")
        add(c, 50, "debit", "2031-03-01", "Food")
        add(c, 300, "debit", "2031-04-02", "Shopping")
        add(c, 900, "credit", "2031-04-02", "Income", "SALARY")
        add(c, 70, "debit", "2031-04-03", "Self Transfer", "ME")

        spent = c.get("/api/reports/breakdown", params={"kind": "spent", "group": "day",
                                                        "start": "2031-03-01", "end": "2031-04-30"}).json()
        assert spent["title"] == "Money you spent" and spent["total"] == 450
        assert [g["key"] for g in spent["groups"]] == ["2031-04-02", "2031-03-01"]      # newest first
        march_day = spent["groups"][1]
        assert march_day["total"] == 150 and march_day["count"] == 2 and len(march_day["items"]) == 2

        by_month = c.get("/api/reports/breakdown", params={"kind": "spent", "group": "month",
                                                           "start": "2031-03-01", "end": "2031-04-30"}).json()
        assert {g["key"]: g["total"] for g in by_month["groups"]} == {"2031-03": 150, "2031-04": 300}

        allt = c.get("/api/reports/breakdown", params={"kind": "received", "group": "all"}).json()
        assert allt["groups"][0]["key"] == "all" and allt["total"] >= 900

        own = c.get("/api/reports/breakdown", params={"kind": "self", "group": "all",
                                                      "start": "2031-04-01", "end": "2031-04-30"}).json()
        assert own["total"] == 70 and own["count"] == 1

        everything = c.get("/api/reports/breakdown", params={"kind": "transactions", "group": "day",
                                                             "start": "2031-04-01", "end": "2031-04-30"}).json()
        assert everything["count"] == 3                                  # the 300, the 900 and the 70


def test_bad_breakdown_requests_are_refused():
    with TestClient(app) as c:
        assert c.get("/api/reports/breakdown", params={"kind": "nonsense"}).status_code == 422
        assert c.get("/api/reports/breakdown", params={"kind": "spent", "start": "2031-05-02",
                                                       "end": "2031-05-01"}).status_code == 422
