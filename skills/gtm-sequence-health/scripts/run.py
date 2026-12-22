"""Outbound sequence health. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, group, bps, require, days, Counter


def evaluate(t, p, cut):
    messages = t["messages"]
    require(all(0 <= days(m["at"], cut) < p["window_days"] for m in messages), "MESSAGE_WINDOW")
    counts = Counter(r["person"] for r in messages)
    pressured = {k for k, v in counts.items() if v > p["max_messages"]}
    rows = []
    for key, batch in group(messages, "sequence").items():
        tally = Counter(m["outcome"] for m in batch)
        n = len(batch) - tally["pending"]
        overlap = len(pressured & {m["person"] for m in batch})
        issues = []
        if overlap:
            issues.append("CONTACT_PRESSURE")
        if tally["pending"]:
            issues.append("PENDING_OUTCOME")
        for status in ("bounce", "complaint"):
            if tally[status] * 10000 > n * p["max_" + status + "_bps"]:
                issues.append(status.upper() + "_LIMIT")
        rows.append(finding(key, issues, final=n, pending=tally["pending"], above_cap=overlap,
                            bounce_bps=bps(tally["bounce"], n), complaint_bps=bps(tally["complaint"], n)))
    return rows, dict(attempts=len(messages), people=len(counts), people_above_cap=len(pressured))


OWNER = 'sales development operations'
NEXT = 'Reconcile pending outcomes and review shared suppression and cadence limits before continuing.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
