"""Contact preference review. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, group, require


def evaluate(t, p, cut):
    for row in t["blocks"] + t["permissions"]:
        require(row["start"] <= cut and (row["end"] is None or row["end"] >= row["start"]), "DATE_RANGE")
    grants = group(t["permissions"], "person")
    blocks = group(t["blocks"], "person")
    rows, suppressed = [], 0
    for request in t["requests"]:
        person, channel = request["person"], request["channel"]
        match = [g for g in grants[person] if g["channel"] == channel and g["purpose"] == request["purpose"]]
        current = max((r["start"] for r in match), default=None)
        latest = [r for r in match if r["start"] == current]
        issues = []
        if any(b["channel"] in (channel, "all") and (b["end"] is None or b["end"] >= cut) for b in blocks[person]):
            issues.append("SUPPRESSED")
            suppressed += 1
        if not latest:
            issues.append("NO_SCOPED_EVIDENCE")
        elif any(r["decision"] == "deny" for r in latest):
            issues.append("DENIED")
        elif any(r["end"] < cut for r in latest):
            issues.append("EXPIRED")
        rows.append(finding(request["id"], issues, latest_evidence_date=current))
    return rows, dict(suppressed=suppressed, requests=len(rows))


OWNER = 'the preference data steward'
NEXT = 'Check the controlling source and obtain an independent permission review before any action.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
