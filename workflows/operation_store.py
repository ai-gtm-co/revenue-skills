"""Create one portable SQLite snapshot. Keep source rows and external systems read-only."""
from contextlib import closing
import sqlite3

from library import ROOT, rt
from operation_inputs import DELIVER, FORECAST, GRAIN, MIGRATE, MOMENTUM, PARITY, ROUTE, fingerprint, packets

WAREHOUSE = ROOT / "warehouse"


def build(db, batch, report):
    rt.require(fingerprint(batch) == report["evidence"], "WRONG_SNAPSHOT")
    db.executescript((WAREHOUSE / "operations.sql").read_text("utf8"))
    tables = batch["tables"]
    results = report["checks"]
    forecast = results[FORECAST]["metrics"]
    grain = results[GRAIN]["metrics"]

    def insert(table, *row):
        # Table names are fixed literals below. Only row values come from the export.
        marks = ",".join("?" for _ in row)
        db.execute(f"INSERT INTO {table} VALUES ({marks})", row)

    def values(key):
        return {r["id"]: r["values"] for r in results[key]["records"]}

    insert("run", 1, batch["scope"], batch["as_of"], batch["currency"], report["evidence"],
           report["state"], forecast["target_minor"], forecast["base_minor"] is not None)
    for gate, decision in report["gates"].items():
        insert("decision", gate, decision["state"], len(decision["blockers"]))
    for name, check in results.items():
        for row in check["records"]:
            for issue in row["issues"]:
                insert("exception", name, row["id"], issue, check["owner"])
    for key, conflicts in report["binding"].items():
        for reason in conflicts:
            insert("exception", "crosswalk-to-receipt", key, reason, "migration lead")
    accounts = dict(packets(batch))[ROUTE]["tables"]["accounts"]
    for row in accounts:
        insert("dim_account", row["id"], row["area"], row["segment"], row["permission"])
    for row in tables["versions"]:
        insert("dim_account_version", row["id"], row["account"], row["area"],
               row["valid_from"], row["valid_to"], row["recorded"])
    for row in tables["wins"]:
        insert("fact_booking", row["id"], row["account"], row["won"], row["recorded"], row["amount_minor"])
    source = rt.index(tables["accounts"])
    for key, row in values(MIGRATE).items():
        plan = row["plan"]
        insert("fact_migration", key, row["target"], row["action"],
               plan and plan["expect"] and plan["expect"]["version"], plan and plan["proposed"]["version"],
               source[key]["amount_minor"])
    for row in results[PARITY]["records"]:
        val = row["values"]
        insert("fact_readback", row["id"], val["planned_version"], val["actual_version"], val["delta_minor"],
               len(val["changed"]), "PERMISSION_EXPANDED" in row["issues"])
    outbox = rt.index(tables["outbox"])
    for key, row in values(DELIVER).items():
        item = outbox[key]
        insert("fact_delivery", row["offset"], row["delivery_key"], item["entity"], item["version"],
               row["state"], row["attempts"], row["earliest"], row["blocked_at"])
    routes = values(ROUTE)
    for row in tables["leads"]:
        insert("fact_request", row["id"], row["account"], row["due"], row["priority"], row["value_minor"])
        for plan in ("baseline", "proposal"):
            route = routes[row["id"]][plan]
            insert("fact_route", row["id"], plan, route["status"], route["rep"], route["minute"])
    momentum = rt.index(results[MOMENTUM]["records"])
    rates = values(FORECAST)
    for row in tables["deals"]:
        key = row["id"]
        signal = momentum[key]["values"]
        insert("fact_opportunity", key, row["account"], row["stage"], row["opened"], row["close"],
               row["amount_minor"], len(signal["buyer_events"]), signal["recent_buyers"],
               bool(momentum[key]["issues"]))
        rate = rates[key]
        insert("fact_estimate", key, rate["status"] == "IN_PERIOD", rate.get("known"), rate.get("wins"),
               rate.get("unknown"), rate.get("base_bps"), rate["low_minor"], rate["base_minor"], rate["high_minor"])
    db.commit()
    rt.require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)] and
               not db.execute("PRAGMA foreign_key_check").fetchall(), "STORAGE")
    rt.require(not db.execute((WAREHOUSE / "reconcile.sql").read_text("utf8")).fetchall(), "GRAIN")
    bridge = db.execute("SELECT * FROM v_booking_bridge").fetchone()
    rt.require(bridge == tuple(grain[x] for x in ("source_minor", "unique_minor", "missing_minor",
                                                  "inflation_minor", "joined_minor")), "BOOKING_BRIDGE")
    totals = db.execute("SELECT booked_minor, downside_minor, base_minor, upside_minor FROM v_forecast").fetchone()
    rt.require(totals == tuple(forecast[x] for x in ("booked_minor", "downside_minor", "base_minor", "upside_minor")),
               "FORECAST_BRIDGE")
    return dict(schema="operations-store/1", authority="none", state=report["state"], evidence=report["evidence"],
                tables=db.execute("SELECT count(*) FROM sqlite_schema WHERE type='table'").fetchone()[0],
                views=db.execute("SELECT count(*) FROM sqlite_schema WHERE type='view'").fetchone()[0],
                exceptions=db.execute("SELECT count(*) FROM exception").fetchone()[0], checks="reconciled")


def write_store(batch, report, path):
    if path.parent.resolve(strict=True) != path.parent.absolute() or path.is_symlink() or path.exists():
        raise ValueError("Choose a new local path")
    with closing(sqlite3.connect(":memory:")) as db:
        result = build(db, batch, report)
        raw = db.serialize()
    with path.open("xb") as out:
        out.write(raw)
    return result
