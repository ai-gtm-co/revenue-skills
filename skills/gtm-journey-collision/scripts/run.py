"""Resolve competing journey steps within contact limits."""
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, group, index, main, require

OWNER = "lifecycle operations"
NEXT = "Resolve the tied steps and missing preferences at the person level before reviewing any next action."


def evaluate(t, p, cut):
    require(p["start_minute"] < p["end_minute"], "HOURS")
    people = index(t["people"])
    proposals = group(t["steps"], "person", people)
    totals = Counter()
    results = []
    for key, person in people.items():
        eligible = []
        excluded = {}
        issues = []
        if person["recent_touches"] >= p["cap"]:
            totals["at_cap"] += 1
        for step in proposals[key]:
            if person["blocked"] or step["permission"] == "off":
                reason = "SUPPRESSED"
            elif step["permission"] == "missing":
                reason = "MISSING_PREFERENCE"
                issues.append(reason)
            elif not p["start_minute"] <= person["local_minute"] < p["end_minute"]:
                reason = "QUIET"
            elif person["recent_touches"] >= p["cap"]:
                reason = "CAPPED"
            else:
                eligible.append(step)
                continue
            excluded[step["id"]] = reason
        best = min((s["priority"] for s in eligible), default=None)
        first = [s for s in eligible if s["priority"] == best]
        if len(first) > 1:
            issues.append("PRIORITY_TIE")
            totals["ties"] += 1
        selected = first[0]["id"] if first and not issues else None
        for s in eligible:
            if s["id"] != selected:
                excluded[s["id"]] = "HOLD" if issues else "LOWER_PRIORITY"
        totals.update(excluded.values())
        totals["selected"] += selected is not None
        results.append(finding(key, issues, selected=selected, excluded=excluded,
                               recent_touches=person["recent_touches"]))
    return results, dict(conflicts=totals["ties"], shortlisted=totals["selected"],
                         capped=totals["CAPPED"], quiet=totals["QUIET"], suppressed=totals["SUPPRESSED"],
                         missing=totals["MISSING_PREFERENCE"], proposed=len(t["steps"]))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
