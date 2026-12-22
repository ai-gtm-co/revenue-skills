"""Schedule one queue against individual working deadlines."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index

OWNER = "Inbound team lead"
NEXT = "Confirm effort and suppression with the queue owner and compare the first displaced request before scheduling."


def choose(jobs, budget):
    # At each occupied duration keep the strongest feasible prefix.
    states = {0: (0, ())}
    for job in sorted(jobs, key=lambda x: (x["remaining_min"], x["id"])):
        for used, (points, ids) in list(states.items()):
            end = used + job["effort_min"]
            if end > min(job["remaining_min"], budget):
                continue
            candidate = points + job["points"], ids + (job["id"],)
            score = lambda item: (-item[0], -len(item[1]), item[1])
            if end not in states or score(candidate) < score(states[end]):
                states[end] = candidate
    used = min(states, key=lambda k: (-states[k][0], -len(states[k][1]), k, states[k][1]))
    return dict(used=used, points=states[used][0], ids=list(states[used][1]))


def evaluate(t, p, cut):
    active = [x for x in t["jobs"] if not x["suppressed"]]
    missing = [x["id"] for x in active if x["effort_min"] is None]
    plan = None if missing else choose(active, p["budget_min"])
    output = []
    for job in t["jobs"]:
        key = job["id"]
        rank = plan["ids"].index(key)+1 if plan and key in plan["ids"] else None
        output.append(finding(key, ["NEED_EFFORT"] if key in missing else [],
                              rank=rank, suppressed=job["suppressed"]))
    return output, dict(missing=len(missing), selected=len(plan["ids"]) if plan else None,
                        points=plan and plan["points"], used_min=plan and plan["used"])


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
