"""Fit independent account investigations into a fixed time budget."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding

OWNER = "sales research lead"
NEXT = "Get the remaining effort estimates, confirm the point rubric and compare the displaced tasks."


def choose(jobs, budget):
    states = {0: (0, ())}
    for row in sorted(jobs, key=lambda r: r["id"]):
        for spent, (score, ids) in list(states.items()):
            cost = spent + row["minutes"]
            if cost > budget:
                continue
            candidate = score + row["points"], ids + (row["id"],)
            prior = states.get(cost)
            if prior is None or (-candidate[0], candidate[1]) < (-prior[0], prior[1]):
                states[cost] = candidate
    used = min(states, key=lambda x: (-states[x][0], x, states[x][1]))
    score, ids = states[used]
    return dict(ids=list(ids), points=score, used=used, remaining=budget-used)


def evaluate(t, p, cut):
    jobs = [r for r in t["jobs"] if not r["restricted"]]
    missing = {r["id"] for r in jobs if r["minutes"] is None}
    choice = None if missing else choose(jobs, p["minutes"])
    out = []
    for r in t["jobs"]:
        issues = ["NO_ESTIMATE"] if r["id"] in missing else []
        selected = False if r["restricted"] else None if not choice else r["id"] in choice["ids"]
        out.append(finding(r["id"], issues, restricted=r["restricted"], selected=selected))
    return out, dict(unknown_effort=len(missing), restricted=len(out)-len(jobs),
                     selected=len(choice["ids"]) if choice else None, points=choice and choice["points"],
                     used_min=choice and choice["used"], remaining_min=choice and choice["remaining"])


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
