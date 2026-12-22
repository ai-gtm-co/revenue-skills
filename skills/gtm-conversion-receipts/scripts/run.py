"""Collapse matching deliveries by source and event ID."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require

OWNER = "Marketing data engineering"
NEXT = "Check disputed delivery fields against the producer record and keep the original source and event pair intact."


def evaluate(t, p, cut):
    orders = {(r["source"], r["event"]): r for r in t["orders"]}
    require(len(orders) == len(t["orders"]), "AMBIGUOUS_SOURCE_KEY")
    deliveries = {k: [] for k in orders}
    for row in t["callbacks"]:
        identity = row["source"], row["event"]
        require(identity in orders, "UNKNOWN_EVENT")
        if row["received_min"] <= p["cut_min"]:
            deliveries[identity].append(row)
    out = []
    for identity, r in orders.items():
        visible = deliveries[identity]
        conflict = any(x["received_min"] < x["occurred_min"] or
                       (x["order"], x["occurred_min"], x["amount_minor"]) !=
                       (r["order"], r["occurred_min"], r["original_minor"]) for x in visible)
        first = None if conflict else min((x["received_min"] for x in visible), default=None)
        out.append(finding(r["id"], ["CONFLICTING_DELIVERY"] if conflict else [],
                           first_min=first, retries=0 if conflict else max(0, len(visible)-1)))
    return out, dict(duplicates=sum(x["values"]["retries"] for x in out),
                     verified=sum(x["values"]["first_min"] is not None for x in out),
                     conflicts=sum(bool(x["issues"]) for x in out))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
