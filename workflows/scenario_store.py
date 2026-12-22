"""Save a proposal comparison to a new SQLite file. Never persist source packets."""
from pathlib import Path
import sqlite3

DDL = Path(__file__).resolve().parents[1] / "warehouse/scenarios.sql"


def store(path, report):
    if (path.suffix not in (".sqlite", ".db") or path.absolute() != path.resolve() or path.is_symlink()
            or report["state"] != "REVIEW" or report["schema"] != "proposal-stress/1"
            or report["authority"] != "none" or report["external_actions"] != 0 or not report["scenarios"]):
        raise ValueError("Expected a checked baseline and unused SQLite path")
    db = sqlite3.connect(":memory:")
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(DDL.read_text(encoding="utf8"))
        db.execute("INSERT INTO cut VALUES (1,?,?,?,?,?,?)", (report["desk"], report["as_of"],
                   report["scope"], report["currency"], report["authority"], report["external_actions"]))
        baseline = report["scenarios"][0]["metrics"]
        for i, row in enumerate(report["scenarios"]):
            if (row["metrics"].keys() != baseline.keys() or
                    (row["state"] == "HOLD") != bool(row["reasons"]) or
                    (i == 0 and (row["reasons"] or row["changes"]))):
                raise ValueError("Scenario shape")
            db.execute("INSERT INTO scenario VALUES (?,1,?,?,?,?)",
                       (i, row["label"], row["setting"], row["value"], row["state"]))
            db.executemany("INSERT INTO exception VALUES (?,?)", [(i, code) for code in row["reasons"]])
            db.executemany("INSERT INTO measure VALUES (?,?,?)", [(i,k,v) for k,v in row["metrics"].items()])
            for source, policy in (("plan", "primary"), ("downside", "downside")):
                db.executemany("INSERT INTO selection VALUES (?,?,?)", [(i,policy,k) for k in row[source]])
            db.executemany("INSERT INTO movement VALUES (?,?,?,?,?,?)",
                           [(i, m["id"], m["was"], m["now"], m["from_route"], m["to_route"])
                            for m in row["changes"]])
        actual = db.execute("SELECT chosen,protected,records_changed FROM planning ORDER BY id").fetchall()
        expected = [(len(r["plan"]), len(r["downside"]), len(r["changes"])) for r in report["scenarios"]]
        if (actual != expected or db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]
                or db.execute("PRAGMA foreign_key_check").fetchall()):
            raise ValueError("Check the stored decisions")
        db.commit()
        content = db.serialize()
    except (sqlite3.Error, AttributeError, OverflowError) as error:
        raise ValueError("Use SQLite 3.37+ with serialization and signed 64-bit metrics") from error
    finally:
        db.close()
    with path.open("xb") as handle:
        handle.write(content)
    return dict(desk=report["desk"], scenarios=len(actual), comparisons=len(actual)-1,
                moved=sum(r[2] for r in actual), tables=6, views=3, authority="none", external_actions=0)
