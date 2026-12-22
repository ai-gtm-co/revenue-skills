"""Compute response deadlines across breaks and closed shifts."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require, group

OWNER = "Revenue systems"
NEXT = "Verify the service calendar and ask the territory owner to supply any missing intervals through the deadline."


def evaluate(t, p, cut):
    shifts = group(t["shifts"], "calendar")
    for windows in shifts.values():
        windows.sort(key=lambda w: w["start_min"])
        end = 0
        for w in windows:
            require(end <= w["start_min"] < w["end_min"], "INVALID_CALENDAR")
            end = w["end_min"]
    out = []
    for r in t["cases"]:
        target, elapsed, due = r["promise_min"], 0, None
        for w in shifts[r["calendar"]]:
            start = max(r["submitted_min"], w["start_min"])
            width = max(0, w["end_min"] - start)
            elapsed += max(0, min(p["cut_min"], w["end_min"]) - start)
            if target <= width:
                due = start + target
                break
            target -= width
        issues = [] if r["verified"] and due is not None else ["CHECK_CALENDAR"]
        left = None if issues else max(0, r["promise_min"] - elapsed)
        out.append(finding(r["id"], issues, due_min=None if issues else due, remaining_min=left))
    return out, dict(unverified=sum(bool(r["issues"]) for r in out),
                     exhausted=sum(r["values"]["remaining_min"] == 0 for r in out),
                     earliest_min=min((r["values"]["due_min"] for r in out if not r["issues"]), default=None))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
