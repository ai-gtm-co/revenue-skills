"""Stage-cohort forecasts with explicit missing labels, support and timing."""
from collections import defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import days, finding, main, require, rounded

OWNER = "forecast owner"
NEXT = "Inspect late evidence and under-supported stages. Present the scenario range with the period gap."


def cohorts(items, cut, end):
    counts, early = defaultdict(lambda: [0, 0, 0]), 0
    for row in items:
        snap, horizon = row["snapshot"], row["horizon"]
        resolved, recorded = row["resolved"], row["recorded"]
        require(snap <= cut and days(snap, horizon) == days(cut, end), "INCOMPARABLE_HORIZON")
        if row["outcome"] == "open":
            require(resolved is None and recorded is None, "OPEN_WITH_RESULT")
        else:
            require(resolved and recorded and snap < resolved <= recorded, "OUTCOME_CLOCK")
        if horizon > cut:
            early += 1
            continue
        cell = counts[row["stage"]]
        cell[2] += 1
        if recorded and recorded <= cut:
            cell[1] += 1
            cell[0] += row["outcome"] == "won" and resolved <= horizon
    return counts, early


def evaluate(t, p, cut):
    start, end, target = p["start"], p["end"], p["target_minor"]
    require(start <= cut < end, "PERIOD")
    ids = [r["id"] for table in t.values() for r in table]
    require(len(ids) == len(set(ids)), "DUPLICATE_OPPORTUNITY")
    cells, early = cohorts(t["history"], cut, end)
    booked = late = 0
    for row in t["wins"]:
        require(start <= row["won"] <= cut and row["won"] <= row["recorded"], "WIN_CLOCK")
        if row["recorded"] <= cut:
            booked += row["amount_minor"]
        else:
            late += 1
    result = []
    low = base = high = booked
    exposed = deferred = largest = 0
    supported = not late
    for row in t["deals"]:
        amount = row["amount_minor"]
        require(row["opened"] <= cut and row["opened"] <= row["close"], "OPEN_CLOCK")
        issues = ["LATE_BOOKING"] if late else []
        if row["close"] > end:
            deferred += amount
            result.append(finding(row["id"], issues, status="OUTSIDE", low_minor=0, base_minor=0, high_minor=0))
            continue
        exposed += amount
        wins, known, total = cells[row["stage"]]
        if known < p["minimum"]:
            issues.append("THIN_SUPPORT")
        if total != known:
            issues.append("UNKNOWN_OUTCOMES")
        if row["close"] < cut:
            issues.append("OVERDUE")
        if known >= p["minimum"] and row["close"] >= cut:
            down = max(0, rounded(wins * 10000, total) - p["stress_bps"])
            rate = rounded(wins * 10000, known)
            up = min(10000, rounded((wins + total - known) * 10000, total) + p["stress_bps"])
        else:
            down, rate, up = 0, None, 10000
            supported = False
        values = [rounded(amount * q, 10000) if q is not None else None for q in (down, rate, up)]
        lo, mid, hi = values
        low += lo
        base += mid or 0
        high += hi
        largest = max(largest, mid or 0)
        result.append(finding(row["id"], issues, status="IN_PERIOD", known=known, wins=wins,
                              unknown=total-known, stage=row["stage"], base_bps=rate,
                              low_bps=down, high_bps=up, low_minor=lo, base_minor=mid, high_minor=hi))
    return result, dict(booked_minor=booked, open_minor=exposed, deferred_minor=deferred, late_bookings=late,
                        unknown_labels=sum(n-k for w,k,n in cells.values()), immature=early,
                        downside_minor=low, base_minor=base if supported else None, upside_minor=high,
                        target_minor=target, gap_minor=max(0, target-base) if supported else None,
                        downside_gap_minor=max(0, target-low), upside_gap_minor=max(0, target-high),
                        without_largest_minor=base-largest if supported else None)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
