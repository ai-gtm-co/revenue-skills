"""Trace repair time to a single cause without multiplying tickets."""
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import bps, finding, group, index, main, require

OWNER = "data stewardship"
NEXT = "Check the event identities, confirm each activity and resolve open tickets before sizing a fix."


def evaluate(t, p, cut):
    tickets = index(t["tickets"])
    repairs = group(t["repairs"], "ticket", tickets)
    ranked = Counter()
    results = []
    excluded = replays = 0
    for key, ticket in tickets.items():
        by_event = {}
        for r in repairs[key]:
            body = (r["cause"], r["work_s"], r["confirmed"])
            require(by_event.setdefault(r["event"], body) == body, "EVENT_CONFLICT")
        replays += len(repairs[key])-len(by_event)
        seen = sum(v[1] for v in by_event.values())
        issues = []
        if ticket["open"]:
            issues.append("OPEN_TICKET")
        if seen != ticket["expected_s"]:
            issues.append("TIME_MISMATCH")
        if any(not v[2] for v in by_event.values()):
            issues.append("UNVERIFIED_REPAIR")
        causes = Counter()
        for cause, seconds, _ in by_event.values():
            causes[cause] += seconds
        if issues:
            excluded += ticket["expected_s"]
        else:
            ranked.update(causes)
        results.append(finding(key, issues, events=len(by_event), recorded_s=seen,
                               expected_s=ticket["expected_s"], by_cause_s=dict(causes)))
    order = sorted(ranked, key=lambda k: (-ranked[k], k))
    for result in results:
        result["values"]["ranked_causes"] = [[k, ranked[k]] for k in order[:10]]
    total = sum(ranked.values())
    return results, dict(excluded_s=excluded, confirmed_s=total, replays=replays,
                         leading_share_bps=bps(ranked[order[0]], total) if order else None,
                         causes=len(ranked), leading_seconds=ranked[order[0]] if order else None)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
