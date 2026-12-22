"""Build a transient relational view and check it against independent contract keys."""
from contextlib import closing
import sqlite3

from library import ROOT, rt

TABLES = ("accounts", "deals", "orders", "lines", "schedule", "postings", "invoices",
          "receipts", "allocations", "milestones", "edges", "usage")
VIEWS = {"orders": "order_bridge", "invoices": "invoice_bridge", "accounts": "account_bridge",
         "deals": "deal_cash_bridge"}


def links(t, control):
    accounts = rt.index(t["accounts"])
    orders = rt.index(t["orders"], "deal")
    contracts = rt.index(control["contracts"], "deal")
    deals = rt.index(t["deals"])
    rt.require(orders.keys() == deals.keys() == contracts.keys(), "DEAL_COVERAGE")
    rt.require(set(accounts) == {r["account"] for r in deals.values()}
               == {r["account"] for r in t["milestones"]}, "ACCOUNT_COVERAGE")
    for key, d in deals.items():
        o = orders[key]
        rt.require(contracts[key] == dict(deal=key, account=d["account"], order=o["id"],
                                         revision=d["revision"], amount=d["amount"])
                   and (o["account"], o["revision"]) == (d["account"], d["revision"]), "CONTRACT_LINK")
    schedule = rt.index(t["schedule"])
    billing = rt.index(control["billing"], "schedule")
    rt.require(billing.keys() == schedule.keys() and
               {r["order"] for r in schedule.values()} == set(rt.index(t["orders"])), "SCHEDULE_COVERAGE")
    rt.require(all(billing[k]["order"] == v["order"] for k, v in schedule.items()), "ORDER_LINK")
    posted = {r["id"]: r for r in t["postings"] if r["kind"] == "invoice"}
    invoicing = rt.index(control["invoicing"], "invoice")
    rt.require(posted.keys() == invoicing.keys() == rt.index(t["invoices"]).keys(), "INVOICE_COVERAGE")
    rt.require(all(invoicing[k]["schedule"] == r["schedule"] for k, r in posted.items()), "INVOICE_LINK")


def materialize(t):
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.executescript((ROOT / "warehouse/revenue.sql").read_text("utf8"))
        with db:
            for name in TABLES:
                fields = [c["name"] for c in db.execute(f'PRAGMA table_info("{name}")')]
                placeholders = ",".join("?" for _ in fields)
                db.executemany(f'INSERT INTO "{name}" VALUES ({placeholders})',
                               ([r[f] for f in fields] for r in t[name]))
        rt.require(not db.execute("PRAGMA foreign_key_check").fetchall(), "KEY_MISMATCH")
        db.execute("PRAGMA query_only = ON")
        result = {k: [dict(r) for r in db.execute(f'SELECT * FROM "{view}" ORDER BY 1, 2')]
                  for k, view in VIEWS.items()}
    for key, rows in result.items():
        rt.require(len(rows) == len(t[key]), "JOIN_CARDINALITY")
    rt.require(all(r["posting_gap_minor"] == 0 for r in result["invoices"]), "RECEIVABLE_MISMATCH")
    return result


def cross_check(views, checks):
    accounts = views["accounts"]
    total = lambda field: sum(a[field] for a in accounts)
    booking, billing, ar = [checks[k]["metrics"] for k in
                            ("booking-handoff", "invoice-reconciliation", "collections-aging")]
    rt.require(total("won_minor") == booking["held_minor"] + booking["matched_minor"], "WON_TOTAL")
    rt.require(sum(row["values"]["billed_minor"] for row in checks["invoice-reconciliation"]["records"])
               == total("billed_minor"), "BILLING_TOTAL")
    rt.require(sum(abs(row["values"]["gap_minor"]) for row in checks["invoice-reconciliation"]["records"])
               == billing["gross_gap_minor"], "GROSS_DIFFERENCE")
    rt.require(all(total(f) == ar[f] for f in ("open_minor", "disputed_minor", "unapplied_minor")), "CASH_TOTAL")
    rt.require(all(a["billed_minor"] == a["open_minor"] + a["applied_minor"]
                   and a["received_minor"] == a["applied_minor"] + a["unapplied_minor"]
                   and min(a["open_minor"], a["unapplied_minor"]) >= 0 for a in accounts), "CASH_BRIDGE")
    deals = rt.group(views["deals"], "account")
    rt.require(all(d["gross_minor"] - d["credit_minor"] == d["billed_minor"]
                   == d["applied_minor"] + d["open_minor"] and min(d["open_minor"], d["applied_minor"]) >= 0
                   for d in views["deals"]), "DEAL_BRIDGE")
    rt.require(all(sum(d[key] for d in deals[a["account"]]) == a[key] for a in accounts
                   for key in ("won_minor", "billed_minor", "applied_minor", "open_minor")), "ACCOUNT_BRIDGE")
    return {key: total(key) for key in accounts[0] if key != "account"}
