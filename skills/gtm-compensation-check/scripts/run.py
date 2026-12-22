"""Commission statement review. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group, require, rounded, Counter


def evaluate(t, p, cut):
    credits = group(t["credits"], "payee", index(t["statements"]))
    rows, total, delta = [], 0, 0
    for s in t["statements"]:
        stream = credits[s["id"]]
        original = {c["id"]: c["amount"] for c in stream if c["reverses"] is None}
        corrections = Counter()
        for c in stream:
            key = c["reverses"]
            if key is not None:
                require(key in original, "REVERSAL_REFERENCE")
                corrections[key] += c["amount"]
                require(corrections[key] <= original[key], "REVERSAL_LIMIT")
        credit = sum(original.values()) - sum(corrections.values())
        base = min(credit, s["quota"])
        extra = credit - base
        modeled = rounded(base * p["base_bps"] + extra * p["accelerated_bps"], 10000)
        diff = modeled - s["reported"]
        total += modeled
        delta += diff
        rows.append(finding(s["id"], ["STATEMENT_DIFFERENCE"] if diff else [], credit_minor=credit,
                            above_quota_minor=extra, modeled_minor=modeled,
                            reported_minor=s["reported"], difference_minor=diff))
    return rows, dict(modeled_minor=total, difference_minor=delta,
                      absolute_difference_minor=sum(abs(r["values"]["difference_minor"]) for r in rows))


OWNER = 'compensation operations'
NEXT = 'Trace the disputed credit and plan revision to the approved statement before any payroll decision.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
