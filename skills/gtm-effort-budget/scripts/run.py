"""Separate setup, active labor and waiting on every request."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, main, require, rounded

OWNER = "revenue operations"
NEXT = "Find the final status of each pending or missing request and record the work needed to obtain it."


def evaluate(t, p, cut):
    jobs = t["jobs"]
    require(jobs, "EMPTY_BATCH")
    work = ("preparation_s", "touch_s", "inspection_s", "repair_s")
    sums = {k: sum(job[k] for job in jobs) for k in work}
    active = sum(sums.values())
    total = active + p["setup_s"]
    labor = rounded(total * p["hour_minor"], 3600)
    compute = sum(job["compute_minor"] for job in jobs)
    known = labor + compute
    findings = []
    for job in jobs:
        status = job["status"]
        require((job["wait_minutes"] is None) == (status == "missing"), "WAIT_EVIDENCE")
        issues = {"closed": [], "pending": ["PENDING_DUTY"], "missing": ["MISSING_FOLLOW_UP"]}[status]
        if known > p["budget_minor"]:
            issues.append("BATCH_OVER_BUDGET")
        findings.append(finding(job["id"], issues, arrival=job["arrival"], status=status,
                                active_s=sum(job[k] for k in work), wait_minutes=job["wait_minutes"]))
    pending = sum(j["status"] == "pending" for j in jobs)
    missing = sum(j["status"] == "missing" for j in jobs)
    return findings, dict(**sums, entries=len(jobs), active_s=active, setup_s=p["setup_s"], total_s=total,
                          labor_minor=labor, compute_minor=compute, known_minor=known,
                          pending=pending, missing=missing, refusals=sum(j["arrival"] == "refused" for j in jobs),
                          unserved=sum(j["arrival"] == "unserved" for j in jobs),
                          observed_wait_minutes=sum(j["wait_minutes"] or 0 for j in jobs),
                          final_per_entry_minor=None if pending or missing else rounded(known, len(jobs)))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
