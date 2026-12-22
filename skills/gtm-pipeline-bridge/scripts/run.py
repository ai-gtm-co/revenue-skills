"""Unweighted, per-currency stock and flow bridge in integer hundredths."""
from collections import Counter, defaultdict
import re
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skillio import command, day, fields, load, money, need, table, token


def snapshot(path, mapping):
    result = {}
    spec = load(mapping) if mapping else None
    if isinstance(spec, dict) and spec.get("schema") == "pipeline-map/1":
        from mapped import mapped
        rows = mapped(path, spec).values()
    else:
        rows = table(path, "id status amount currency close", mapping)
    for row in rows:
        key = token(row["id"])
        need(key not in result, "Repeated deal in one snapshot")
        need(row["status"] in ("open", "won", "lost"), "Normalize open, won and lost")
        need(re.fullmatch("[A-Z]{3}", row["currency"]), "Check currency codes")
        result[key] = {**row, "close": day(row["close"]), "amount": money(row["amount"])}
    return result


def run(before, after, period, mapping=None):
    return bridge(snapshot(before, mapping), snapshot(after, mapping), load(period))


def bridge(a, b, cfg):
    fields(cfg, "start end")
    lo, hi = day(cfg["start"]), day(cfg["end"])
    need(lo <= hi, "Reversed period")
    need(a or b, "Both snapshots are empty")
    buckets, details = defaultdict(Counter), []
    def inside(row):
        return row and row["status"] == "open" and lo <= row["close"] <= hi
    def post(row, reason, delta):
        buckets[row["currency"]][reason] += delta
        details.append({"id": row["id"], "currency": row["currency"], "reason": reason,
                        "change": delta})
    for key in sorted(a.keys() | b.keys()):
        old, new = a.get(key), b.get(key)
        if inside(old):
            buckets[old["currency"]]["opening"] += old["amount"]
        if inside(new):
            buckets[new["currency"]]["closing"] += new["amount"]
        if inside(old) and inside(new):
            if old["currency"] != new["currency"]:
                post(old, "currency-out", -old["amount"])
                post(new, "currency-in", new["amount"])
            elif new["amount"] != old["amount"]:
                post(new, "resized", new["amount"] - old["amount"])
        elif inside(old):
            kind = ("disappeared" if not new else new["status"] if new["status"] != "open" else
                    "slipped-later" if new["close"] > hi else "moved-earlier")
            post(old, kind, -old["amount"])
        elif inside(new):
            kind = ("appeared" if not old else "reopened" if old["status"] != "open" else
                    "pulled-in" if old["close"] > hi else "pushed-in")
            post(new, kind, new["amount"])
    totals = {}
    for k, row in sorted(buckets.items()):
        flows = {i: v for i, v in sorted(row.items()) if i not in {"opening", "closing"}}
        diff = row["closing"] - row["opening"] - sum(flows.values())
        need(diff == 0, "Residual movement")
        totals[k] = {"opening": row["opening"], "flows": flows, "closing": row["closing"], "residual": diff}
    return {"unit":"hundredths", "period":cfg, "bridge":totals,
            "records": {"before":len(a), "after":len(b)},
            "changes":sorted(details, key=lambda r:(r["currency"], -abs(r["change"]), r["id"]))}


if __name__ == "__main__":
    raise SystemExit(command(run, "before.csv", "after.csv", "period.json", csv_mode=True))
