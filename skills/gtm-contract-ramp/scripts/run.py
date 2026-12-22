"""Rebuild a monthly charge across mid-period price changes."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import days, finding, group, index, main, require, rounded

OWNER = "billing operations"
NEXT = "Match the effective date, approved period price and service dates to the invoiced subscription."


def evaluate(t, p, cut):
    start, end = p["period_start"], p["period_end"]
    span = days(start, end)
    require(1 <= span <= 366 and days(cut, end) <= 1, "OPEN_PERIOD")
    subs = index(t["subscriptions"])
    rates = group(t["rates"], "subscription", subs)
    results = []
    gross = net = unpriced = total = 0
    for key, sub in subs.items():
        lo, hi = max(start, sub["start"]), min(end, sub["end"])
        require(lo < hi, "SERVICE_RANGE")
        cursor = lo
        issues = []
        numerator = 0
        for row in sorted(rates[key], key=lambda r: (r["start"], r["end"])):
            require(row["start"] < row["end"], "RATE_RANGE")
            a, b = max(row["start"], lo), min(row["end"], hi)
            if b <= a:
                continue
            if not row["approved"]:
                issues.append("UNAPPROVED_RATE")
            if a != cursor:
                issues.append("RATE_GAP" if a > cursor else "RATE_OVERLAP")
            numerator += days(a, b)*row["period_minor"]
            cursor = max(cursor, b)
        if cursor < hi:
            issues.append("RATE_GAP")
        expected = delta = None
        if issues:
            unpriced += 1
        else:
            expected = rounded(numerator, span)
            delta = sub["billed_minor"]-expected
            if delta:
                issues.append("OVERBILLED" if delta > 0 else "UNDERBILLED")
            total += expected
            net += delta
            gross += abs(delta)
        results.append(finding(key, issues, service_days=days(lo, hi), expected_minor=expected,
                               billed_minor=sub["billed_minor"], delta_minor=delta))
    return results, dict(unpriced=unpriced, contracted_minor=total if not unpriced else None,
                         gross_gap_minor=gross if not unpriced else None, net_gap_minor=net if not unpriced else None)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
