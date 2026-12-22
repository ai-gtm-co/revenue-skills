"""Normalize effort per completed task and flag changes in how it was measured."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, bps, rounded

OWNER = "customer analytics"
NEXT = "Have the analyst verify both cohorts, units, completed tasks and the method used in each period."


def evaluate(t, p, cut):
    output = []
    for r in t["outcomes"]:
        issues = []
        if not r["verified"]:
            issues.append("VERIFY_OUTCOME")
        if not r["first"] <= r["last"] < r["next_first"] <= r["next_last"] <= cut:
            issues.append("PERIOD_CONFLICT")
        same = all(r[k] == r["later_" + k] for k in ("task", "method", "cohort"))
        n, m = r["tasks"], r["later_tasks"]
        observed = min(n, m) >= p["minimum_tasks"]
        valid = not issues and same and observed
        baseline = r["seconds"] * m
        diff = baseline - r["later_seconds"] * n
        output.append(finding(r["id"], issues, comparable=valid, same_method_and_scope=same,
                              enough=observed, gap_s=rounded(diff, n) if valid else None,
                              saving_bps=bps(diff, baseline) if valid else None))
    values = [r["values"] for r in output]
    return output, dict(comparable=sum(v["comparable"] for v in values),
                        changed=sum(not v["same_method_and_scope"] for v in values),
                        too_small=sum(not v["enough"] for v in values),
                        increases=sum(v["gap_s"] is not None and v["gap_s"] < 0 for v in values))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
