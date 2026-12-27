"""Bind each placement to the reviewed asset and landing page."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, index, require

OWNER = "brand operations"
NEXT = "Retrieve the approval for this exact asset, landing revision, market and flight interval."


def gaps(first, until, grant):
    """Half-open service days outside the term, without expanding a long flight."""
    if not grant or grant["withdrawn"]:
        return [dict(first=first, until=until)]
    intervals = ((first, min(until, grant["issued"])), (max(first, grant["expires"]), until))
    return [dict(first=start, until=end) for start, end in intervals if start < end]


def evaluate(t, p, cut, review_date=None):
    grants = index(t["approvals"])
    fields = ("channel", "market", "asset", "version", "page", "revision")
    out = []
    for x in t["placements"]:
        require(x["first"] < x["until"], "FLIGHT_INTERVAL")
        a = grants.get(x["approval"])
        issues = []
        diff = []
        if not a:
            issues.append("MISSING_REVIEW")
        else:
            diff = [k for k in fields if x[k] != a[k]]
            if diff:
                issues.append("SUBJECT_MISMATCH")
            if a["withdrawn"]:
                issues.append("WITHDRAWN")
            require(a["issued"] < a["expires"], "APPROVAL_INTERVAL")
            if not (a["issued"] <= min(cut, x["first"]) and a["expires"] >= x["until"]
                    and (review_date or cut) < a["expires"]):
                issues.append("TERM_GAP")
        values = dict(changed=diff, covered=not issues, approval=x["approval"],
                      uncovered=gaps(x["first"], x["until"], None if diff else a))
        out.append(finding(x["id"], issues, **values))
    n = sum(bool(r["issues"]) for r in out)
    return out, dict(blocked=n, covered=len(out)-n,
                     mismatched=sum("SUBJECT_MISMATCH" in r["issues"] for r in out))


if __name__ == "__main__":
    from agent import detail_main
    raise SystemExit(detail_main())
