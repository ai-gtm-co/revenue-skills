"""Build an optional local decision store from verified linked reviews. No raw exports."""
from pathlib import Path
import sqlite3

DDL = Path(__file__).resolve().parents[1] / "warehouse/reviews.sql"


def insert(db, edition, report):
    if (report["population"] != "CHECKED" or report["authority"] != "none"
            or report["external_actions"] or len(report["checks"]) != 4):
        raise ValueError("Expected a full local review")
    db.execute("INSERT INTO review VALUES (?,?,?,?,?,?,?,?)",
               (edition, report["desk"], report["as_of"], report["scope"], report["currency"],
                report["state"], report["held_checks"], report["linked_exceptions"]))
    db.executemany("INSERT INTO assessment VALUES (?,?,?,?,?,?,?)",
                   [(edition, k, r["owner"], r["state"], r["held"], r["total"], r["next"])
                    for k, r in report["checks"].items()])
    db.executemany("INSERT INTO measure VALUES (?,?,?)",
                   [(edition, k, v) for k, v in report["metrics"].items()])
    for r in report["trace"]:
        db.execute("INSERT INTO linked_record VALUES (?,?,?,?)", (edition, r["id"], r["action"], r["hold"]))
        db.executemany("INSERT INTO reason VALUES (?,?,?)",
                       [(edition, r["id"], reason) for reason in r["reasons"]])
        native = report["desk"] == "dispatches"
        if native:
            db.execute("INSERT INTO native_balance VALUES (?,?,?,?)",
                       (edition, r["id"], r["values"]["currency"], r["values"]["net_minor"]))
        db.executemany("INSERT INTO observation VALUES (?,?,?,?)",
                       [(edition, r["id"], k, v) for k, v in r["values"].items()
                        if (v is None or type(v) in (int, bool)) and not (native and k == "net_minor")])
    count, = db.execute("SELECT count(*) FROM worklist WHERE edition=?", (edition,)).fetchone()
    if count != report["linked_exceptions"]:
        raise ValueError("Unexpected review population")


def store(path, current, original=None):
    if path.suffix not in (".sqlite", ".db") or path.absolute() != path.resolve() or path.is_symlink():
        raise ValueError("Choose a new local database path")
    db = sqlite3.connect(":memory:")
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(DDL.read_text(encoding="utf8"))
        insert(db, "current", current)
        if original is not None:
            if any(current[k] != original[k] for k in ("desk", "scope", "currency")):
                raise ValueError("Incompatible reviews")
            insert(db, "original", original)
            shared, = db.execute("SELECT count(*) FROM transitions").fetchone()
            if not (len(original["trace"]) == shared == len(current["trace"])):
                raise ValueError("Population drift")
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)] or db.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("Inconsistent review store")
        db.commit()
        payload = db.serialize()
    except (sqlite3.Error, OverflowError, AttributeError) as exc:
        raise ValueError("Use SQLite 3.37+ with serialization and whole signed 64-bit measures") from exc
    finally:
        db.close()
    with path.open("xb") as handle:
        handle.write(payload)
    return dict(authority="none", external_actions=0, desk=current["desk"], editions=1+int(original is not None),
                tables=6, views=4, linked_records=len(current["trace"]), state=current["state"])
