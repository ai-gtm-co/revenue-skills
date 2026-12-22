"""Reconcile effective-dated joins at fact grain before aggregation."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, group, main, require

OWNER = "analytics engineering"
NEXT = "Inspect the disputed intervals, preserve the original cut and replay only from the corrected history."


def evaluate(t, p, cut):
    total = matched = missing = extra = unavailable = 0
    result = []
    versions = group(t["versions"], "account")
    for row in t["versions"]:
        require(row["valid_to"] is None or row["valid_to"] > row["valid_from"], "REVERSED_INTERVAL")
    for fact in t["facts"]:
        day = fact["effective"]
        require(day <= fact["recorded"], "FACT_CLOCK")
        if fact["recorded"] > cut:
            unavailable += 1
            result.append(finding(fact["id"], ["UNAVAILABLE"], versions=[], joined_minor=None))
            continue
        amount = fact["amount_minor"]
        candidates = [row["id"] for row in versions[fact["account"]]
                      if row["recorded"] <= cut and row["valid_from"] <= day
                      and (row["valid_to"] is None or day < row["valid_to"])]
        total += amount
        issues = []
        if len(candidates) == 1:
            matched += amount
        elif candidates:
            issues.append("FANOUT")
            extra += amount * (len(candidates) - 1)
        else:
            issues.append("NO_VERSION")
            missing += amount
        result.append(finding(fact["id"], issues, versions=candidates,
                              joined_minor=amount * len(candidates)))
    return result, dict(source_minor=total, unique_minor=matched, inflation_minor=extra,
                        missing_minor=missing, joined_minor=total+extra-missing, unavailable=unavailable)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
