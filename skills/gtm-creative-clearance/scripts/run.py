"""Bind each placement to the reviewed asset and landing page."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, index, require, main

OWNER = "brand operations"
NEXT = "Retrieve the approval for this exact asset, landing revision, market and flight interval."


def evaluate(t, p, cut):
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
            if not (a["issued"] <= min(cut, x["first"]) and a["expires"] >= x["until"] and cut < a["expires"]):
                issues.append("TERM_GAP")
        out.append(finding(x["id"], issues, changed=diff, covered=not issues))
    n = sum(bool(r["issues"]) for r in out)
    return out, dict(blocked=n, covered=len(out)-n,
                     mismatched=sum("SUBJECT_MISMATCH" in r["issues"] for r in out))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
