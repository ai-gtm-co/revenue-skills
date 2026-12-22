"""Reconstruct last eligible touch from dated evidence."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group

OWNER = "Attribution analyst"
NEXT = "Verify the subject crosswalk, purpose and click receipt with the measurement owner before assigning credit."


def evaluate(t, p, cut):
    events = index(t["conversions"])
    touches = group(t["touches"], "conversion", events)
    out = []
    for key, event in events.items():
        seen = min(event["evidence_min"], p["cut_min"])
        stamp = event["occurred_min"]
        issues, options = [], []
        for row in touches[key]:
            if row["known_min"] > seen or not row["allowed"]:
                continue
            if row["clicked_min"] > row["known_min"]:
                issues.append("CLICK_AFTER_RECEIPT")
            if not 0 <= stamp - row["clicked_min"] <= p["lookback_min"] or stamp > seen:
                continue
            if not row["verified"] or row["subject"] != event["subject"]:
                issues.append("CHECK_SUBJECT")
            else:
                options.append(row)
        latest = max((r["clicked_min"] for r in options), default=None)
        campaigns = {r["campaign"] for r in options if r["clicked_min"] == latest}
        if len(campaigns) > 1:
            issues.append("TIED_CAMPAIGNS")
        out.append(finding(key, issues, campaign=next(iter(campaigns)) if campaigns and not issues else None,
                           lag_min=stamp-latest if latest is not None and not issues else None))
    return out, dict(unassigned=sum(x["values"]["campaign"] is None and not x["issues"] for x in out),
                     attributed=sum(x["values"]["campaign"] is not None for x in out),
                     disputed=sum(bool(x["issues"]) for x in out))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
