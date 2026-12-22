"""Order partition repairs within a time and credit budget."""
from collections import defaultdict
import heapq
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, index, main, require

OWNER = "integration operations"
NEXT = "Resolve the original receipt, compare exact revisions and reserve both time and compute for downstream checks."


def evaluate(t, p, cut):
    jobs = index(t["jobs"])
    index(t["jobs"], "target")
    parents = defaultdict(set)
    children = defaultdict(set)
    for r in t["dependencies"]:
        a, b = r["before"], r["after"]
        require(a in jobs and b in jobs and a not in parents[b], "EDGE")
        parents[b].add(a)
        children[a].add(b)
    degree = {k: len(parents[k]) for k in jobs}
    ready = [(jobs[k]["priority"], k) for k, d in degree.items() if d == 0]
    heapq.heapify(ready)
    results = []
    status = {}
    required_min = required_credits = time = credits = planned = 0
    certain = True
    while ready:
        _, key = heapq.heappop(ready)
        job = jobs[key]
        issues = []
        blocked_by = sorted(k for k in parents[key] if status[k] == "BLOCKED")
        if blocked_by:
            issues.append("PREDECESSOR")
        if job["expected_revision"] != job["observed_revision"]:
            issues.append("REVISION_DRIFT")
            certain = False
        if job["receipt"] == "unknown":
            issues.append("LOOKUP_RECEIPT")
            certain = False
        start = order = None
        if job["receipt"] == "verified":
            if any(status[k] != "VERIFIED" for k in parents[key]):
                issues.append("VERIFY_DEPENDENCIES")
                certain = False
            status[key] = "BLOCKED" if issues else "VERIFIED"
        else:
            required_min += job["minutes"]
            required_credits += job["credits"]
            if not issues:
                if time + job["minutes"] > p["window_min"]:
                    issues.append("WINDOW")
                if credits + job["credits"] > p["budget"]:
                    issues.append("CREDITS")
            status[key] = "BLOCKED" if issues else "PLANNED"
            if not issues:
                start = time
                time += job["minutes"]
                credits += job["credits"]
                planned += 1
                order = planned
        results.append(finding(key, issues, target=job["target"], action=status[key], order=order,
                               start_min=start, blocked_by=blocked_by, verify_first=sorted(parents[key])))
        for k in children[key]:
            degree[k] -= 1
            if not degree[k]:
                heapq.heappush(ready, (jobs[k]["priority"], k))
    require(len(results) == len(jobs), "DEPENDENCY_CYCLE")
    return results, dict(blocked=sum(s == "BLOCKED" for s in status.values()), planned=planned,
                         minutes_used=time, credits_used=credits,
                         extra_min=max(0, required_min-p["window_min"]) if certain else None,
                         extra_credits=max(0, required_credits-p["budget"]) if certain else None)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
