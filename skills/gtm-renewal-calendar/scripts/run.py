"""Renewal notice calendar. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group, day, days, timedelta


def evaluate(t, p, cut):
    terms = group(t["terms"], "contract", index(t["contracts"]))
    rows, today, soon, late = [], 0, 0, 0
    for c in t["contracts"]:
        current = [r for r in terms[c["id"]] if r["revision"] == c["revision"] and r["effective"] <= cut]
        issues = ["UNASSIGNED"] if not c["owner"] else []
        if len(current) != 1:
            issues.append("REVISION")
        elif current[0]["convention"] != "calendar" or current[0]["term_end"] < current[0]["effective"]:
            issues.append("TERM_REVIEW")
        due, left = None, None
        if not issues:
            term = current[0]
            due = (day(term["term_end"]) - timedelta(days=term["notice_days"])).isoformat()
            left = days(cut, due)
            if left < 0:
                late += c["recurring"]
                issues.append("PAST_NOTICE_DATE")
            elif left <= p["lookahead_days"]:
                soon += c["recurring"]
                today += int(left == 0)
        rows.append(finding(c["id"], issues, notice_day=due, days_left=left, owner=c["owner"]))
    return rows, dict(due_today=today, approaching_minor=soon, overdue_minor=late)


OWNER = 'renewal operations'
NEXT = 'Confirm the operative amendment and notice convention with the agreement owner.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
