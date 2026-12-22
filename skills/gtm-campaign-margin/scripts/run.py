"""Bound campaign contribution after returns and delivery costs."""
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, main, require, rounded

OWNER = "growth finance"
NEXT = "Check final returns, delivery costs and the missing-person bounds against the original assignments."


def evaluate(t, p, cut):
    stats = {a: Counter() for a in ("control", "treatment")}
    results = []
    for row in t["outcomes"]:
        group = stats[row["arm"]]
        group["n"] += 1
        known = row["final_day"]
        amounts = [row[k] for k in ("gross_minor", "refund_minor", "service_minor")]
        require(all((v is None) == (known is None) for v in amounts), "PARTIAL_OUTCOME")
        issue, contribution = [], None
        if not known or known > cut:
            issue.append("MISSING_OUTCOME")
            group["missing"] += 1
        else:
            gross, refund, service = amounts
            contribution = gross-refund-service
            require(refund <= gross and -p["max_loss_minor"] <= contribution <= p["max_gain_minor"],
                    "OUTSIDE_BOUNDS")
            group["total"] += contribution
        results.append(finding(row["id"], issue, arm=row["arm"], contribution_minor=contribution))
    a, b = stats["treatment"], stats["control"]
    n, m = a["n"], b["n"]
    require(n and m, "MISSING_ARM")
    low = (a["total"] - p["max_loss_minor"]*a["missing"])*m - (b["total"]+p["max_gain_minor"]*b["missing"])*n
    high = (a["total"] + p["max_gain_minor"]*a["missing"])*m - (b["total"]-p["max_loss_minor"]*b["missing"])*n
    spend = p["spend_minor"]
    missing = a["missing"] + b["missing"]
    return results, dict(treatment=n, control=m, missing=missing, spend_minor=spend,
                         low_minor=low//m-spend, high_minor=-(-high//m)-spend,
                         conservative_spend_ceiling_minor=low//m if low >= 0 else None,
                         complete_contrast_minor=None if missing else rounded(low, m)-spend)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
