"""Compare assigned groups while keeping missing outcomes and crossover in the denominator."""
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import bps, days, finding, main, require


OWNER = "growth measurement"
NEXT = "Check assignment balance, follow-up and crossover before interpreting the difference in conversion."


def evaluate(t, p, cut):
    totals = {"treatment": Counter(), "holdout": Counter()}
    results = []
    for row in t["assignments"]:
        start, known = row["assigned"], row["recorded"]
        require(start <= cut and ((known is None) == (row["converted"] is None)), "LABEL_SCOPE")
        require(not known or days(start, known) >= p["window_days"], "PREMATURE_LABEL")
        group = totals[row["arm"]]
        group["size"] += 1
        issues = []
        if row["crossed"]:
            issues.append("CROSSOVER")
            group["crossover"] += 1
        if days(start, cut) < p["window_days"]:
            issues.append("IMMATURE")
            group["unknown"] += 1
        elif not known or known > cut:
            issues.append("UNOBSERVED")
            group["unknown"] += 1
        else:
            group["wins"] += row["converted"]
        results.append(finding(row["id"], issues, assigned_arm=row["arm"]))
    a, b = totals["treatment"], totals["holdout"]
    n, m = a["size"], b["size"]
    require(n and m, "EMPTY_ARM")
    difference = abs(n*10000 - p["planned_bps"]*(n+m))
    balanced = difference <= p["tolerance_bps"] * (n+m)
    enough = min(n, m) >= p["min_per_arm"]
    for result in results:
        if not balanced:
            result["issues"].append("SPLIT_DRIFT")
        if not enough:
            result["issues"].append("SMALL_ARM")
        result["issues"].sort()
    # Round the lower endpoint down and upper endpoint up to keep the full range.
    low = a["wins"]*m - (b["wins"] + b["unknown"])*n
    high = (a["wins"] + a["unknown"])*m - b["wins"]*n
    missing = a["unknown"] + b["unknown"]
    return results, dict(treatment=n, holdout=m, treatment_converted=a["wins"], holdout_converted=b["wins"],
                         missing=missing, crossover=a["crossover"]+b["crossover"], allocation_bps=bps(n,n+m),
                         low_bps=low*10000//(n*m), high_bps=-((-high*10000)//(n*m)),
                         difference_bps=bps(low, n*m) if not missing and balanced and enough else None)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
