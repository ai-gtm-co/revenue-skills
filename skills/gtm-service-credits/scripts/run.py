"""Measure overlapping outages once before pricing credits."""
from collections import defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, group, index, main, require, rounded

OWNER = "customer operations"
NEXT = "Verify interval overlap, maintenance exclusions and the eligible service charge for each account."


def duration(events, period):
    edges = defaultdict(lambda: [0, 0])
    raw = 0
    for r in events:
        a, b = r["start_min"], r["end_min"]
        require(a < b <= period, "INCIDENT_RANGE")
        i = int(r["kind"] == "maintenance")
        edges[a][i] += 1
        edges[b][i] -= 1
        if i == 0:
            raw += b-a
    previous = down = planned = unique = chargeable = 0
    for minute, (x, y) in sorted(edges.items()):
        if down:
            unique += minute-previous
            if not planned:
                chargeable += minute-previous
        previous, down, planned = minute, down+x, planned+y
    return raw, unique, chargeable


def evaluate(t, p, cut):
    require(p["first_min"] < p["second_min"] <= p["period_min"]
            and p["first_bps"] <= p["second_bps"], "TIERS")
    subs = index(t["subscriptions"])
    events = group(t["events"], "subscription", subs)
    rows = []
    total = gap = missing = excluded = 0
    for k, r in subs.items():
        raw, distinct, counted = duration(events[k], p["period_min"])
        issues = []
        amount = None
        if r["complete"]:
            tier = (p["second_bps"] if counted >= p["second_min"] else
                    p["first_bps"] if counted >= p["first_min"] else 0)
            amount = rounded(r["base_minor"] * tier, 10000)
            total += amount
            excluded += raw-counted
            gap += abs(r["credit_minor"] - amount)
            if r["credit_minor"] != amount:
                issues.append("STATEMENT_MISMATCH")
        else:
            missing += 1
            issues.append("INCOMPLETE_INCIDENTS")
        rows.append(finding(k, issues, reported_min=raw, union_min=distinct, maintenance_overlap=distinct-counted,
                            qualifying_min=counted if r["complete"] else None, expected_minor=amount))
    return rows, dict(credit_minor=None if missing else total, unverified=missing,
                      gross_credit_gap_minor=None if missing else gap, excluded_minutes=None if missing else excluded)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
