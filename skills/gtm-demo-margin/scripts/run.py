"""Rebuild route value after prep, delivery and travel."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, require, rounded, main

OWNER = "sales finance"
NEXT = "Reconcile the price window and cost basis with finance before ranking this route."


def evaluate(t, p, cut):
    out, seen = [], set()
    for r in t["routes"]:
        pair = r["request"], r["slot"]
        require(pair not in seen and r["quoted_on"] < r["valid_until"], "ROUTE_OR_DATE")
        seen.add(pair)
        cost = rounded((r["delivery_min"] + r["prep_min"]) * r["hourly_minor"], 60)
        current = r["quoted_on"] <= cut < r["valid_until"]
        value = r["gross_minor"] - cost - r["travel_minor"] if current else None
        reasons = ["PRICE_WINDOW"] if not current else ["NO_MARGIN"] if value <= 0 else []
        out.append(finding(r["id"], reasons, labor_minor=cost, net_minor=value))
    priced = [r["values"]["net_minor"] for r in out if r["values"]["net_minor"] is not None]
    positive = [v for v in priced if v > 0]
    return out, dict(unpriced=len(out)-len(priced), nonpositive=len(priced)-len(positive),
                     supported=len(positive), highest_minor=max(positive, default=None))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
