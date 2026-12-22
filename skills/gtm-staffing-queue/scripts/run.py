"""Replay a priority queue against actual shift windows."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, group, main, require

OWNER = "service operations"
NEXT = "Check the lane, net shift boundaries and uninterrupted handling time for each failed placement."


def evaluate(t, p, cut):
    shifts, jobs = t["shifts"], t["jobs"]
    require(jobs and shifts, "EMPTY_ROTA")
    for same in group(shifts, "agent").values():
        end = 0
        for s in sorted(same, key=lambda r: r["start_min"]):
            require(end <= s["start_min"] < s["end_min"], "SHIFT_OVERLAP")
            end = s["end_min"]
    free = {s["id"]: s["start_min"] for s in shifts}
    require(all(j["due_min"] >= j["arrival_min"] for j in jobs), "CLOCK")
    order = sorted(jobs, key=lambda j: (j["priority"], j["due_min"], j["arrival_min"], j["id"]))
    remaining = {r["id"]: r for r in order}
    events = {j["arrival_min"] for j in jobs} | set(free.values())
    results = []
    late = busy = 0
    while remaining and events:
        now = min(events)
        events.remove(now)
        openings = {}
        for s in shifts:
            if free[s["id"]] <= now < s["end_min"]:
                openings.setdefault(s["lane"], []).append((s["end_min"], s["agent"], s["id"]))
        for lane in openings:
            openings[lane].sort()
        for key, job in list(remaining.items()):
            if job["arrival_min"] > now:
                continue
            options = openings.get(job["lane"], [])
            finish = now + job["work_min"]
            slot = next((x for x in options if x[0] >= finish), None)
            if slot is None:
                continue
            options.remove(slot)
            _, agent, shift = slot
            free[shift] = finish
            events.add(finish)
            delay = max(0, finish-job["due_min"])
            results.append(finding(key, ["LATE"] if delay else [], agent=agent, shift=shift,
                                   start_min=now, finish_min=finish, wait_min=now-job["arrival_min"], late_min=delay))
            late += delay > 0
            busy += job["work_min"]
            del remaining[key]
    for key in remaining:
        results.append(finding(key, ["NO_CONTIGUOUS_SLOT"], wait_min=None))
    available = sum(s["end_min"]-s["start_min"] for s in shifts)
    return results, dict(late=late, unplaced=len(remaining), on_time=len(jobs)-late-len(remaining),
                         busy_min=busy, idle_min=available-busy, staffed_min=available,
                         uncovered_min=sum(j["work_min"] for j in remaining.values()))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
