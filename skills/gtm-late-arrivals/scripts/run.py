"""Compare an immutable close with later event evidence."""
from collections import Counter, defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import days, finding, index, main, require

OWNER = "warehouse operations"
NEXT = "Inspect late sales and refunds by effective day and confirm the destination readback."


def evaluate(t, p, cut):
    partitions = index(t["partitions"], "business_day")
    closed = p["closed_on"]
    require(partitions and max(partitions) <= closed <= cut
            and days(min(partitions), max(partitions))+1 == len(partitions), "PARTITION_SCOPE")
    bodies, duplicates = {}, 0
    at_close, current = defaultdict(Counter), defaultdict(Counter)
    for e in sorted(t["events"], key=lambda r: r["recorded"]):
        if e["recorded"] > cut:
            continue
        day = e["effective"]
        require(day in partitions and day <= e["recorded"], "EVENT_SCOPE")
        key = e["producer"], e["event_key"]
        body = day, e["kind"], e["amount_minor"]
        if key in bodies:
            require(bodies[key] == body, "EVENT_CONFLICT")
            duplicates += 1
            continue
        bodies[key] = body
        current[day][e["kind"]] += e["amount_minor"]
        if e["recorded"] <= closed:
            at_close[day][e["kind"]] += e["amount_minor"]
    gross = delta = backfill = 0
    results = []
    for d, r in partitions.items():
        old, revised = at_close[d], current[d]
        require((old["sale"], old["refund"]) == (r["booked_minor"], r["reported_refunds_minor"]),
                "FROZEN_CLOSE")
        gap = abs(revised["sale"]-r["loaded_sales_minor"])+abs(revised["refund"]-r["loaded_refunds_minor"])
        change = revised["sale"]-revised["refund"]-old["sale"]+old["refund"]
        outside = days(d, cut) >= p["lookback_days"]
        issues = ["BACKFILL" if outside else "REFRESH"] if gap else []
        results.append(finding(r["id"], issues, day=d, new_sales_minor=revised["sale"],
                               new_refunds_minor=revised["refund"], delta_minor=change, gap_minor=gap))
        gross += gap
        delta += change
        backfill += bool(gap and outside)
    return results, dict(gross_gap_minor=gross, net_restatement_minor=delta,
                         backfill_days=backfill, replayed=duplicates)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
