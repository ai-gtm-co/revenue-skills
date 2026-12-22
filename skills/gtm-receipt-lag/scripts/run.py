"""Separate form occurrence from first visible receipt."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group

OWNER = "Marketing operations"
NEXT = "Compare the original form timestamp with the first accepted delivery and confirm both against the intake log."


def evaluate(t, p, cut):
    requests = index(t["requests"])
    attempts = group(t["receipts"], "request", requests)
    out = []
    for key, r in requests.items():
        visible = [x for x in attempts[key] if x["received_min"] <= p["cut_min"]]
        hits = sorted(x["received_min"] for x in visible if x["accepted"])
        first = hits[0] if hits else None
        issues = []
        if not r["verified"]:
            issues.append("CHECK_SUBMISSION")
        if any(x["received_min"] < r["submitted_min"] for x in visible):
            issues.append("RECEIPT_BEFORE_SUBMISSION")
        lag = first - r["submitted_min"] if hits and not issues else None
        out.append(finding(key, issues, received_min=first, lag_min=lag,
                           retries=max(0, len(hits)-1), slow=lag is not None and lag > p["max_lag_min"]))
    facts = [r["values"] for r in out]
    return out, dict(hidden=sum(x["received_min"] is None for x in facts),
                     delayed=sum(x["slow"] for x in facts), retries=sum(x["retries"] for x in facts),
                     longest_min=max((x["lag_min"] for x in facts if x["lag_min"] is not None), default=None))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
