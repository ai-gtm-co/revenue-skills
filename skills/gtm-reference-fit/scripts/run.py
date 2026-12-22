"""Match buyer needs to relevant customer stories without assigning an advocate twice."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require, index, group

OWNER = "deal support"
NEXT = "Review conflicts and fit with the account owner, then remove unavailable advocates and solve the whole batch again."


def choose(requests, possible):
    """Enumerate at most four choices per request, including no match."""
    best = None

    def visit(i, chosen, used, points):
        nonlocal best
        if i == len(keys):
            rank = (-len(chosen), -points, tuple(chosen.items()))
            if best is None or rank < best[0]:
                best = rank, dict(chosen)
            return
        key = keys[i]
        visit(i + 1, chosen, used, points)
        for row in possible.get(key, []):
            advocate = row["advocate"]
            if advocate not in used:
                chosen[key] = advocate
                visit(i + 1, chosen, used | {advocate}, points + row["points"])
                del chosen[key]

    keys = sorted(requests)
    visit(0, {}, set(), 0)
    return best[1], -best[0][1]


def evaluate(t, p, cut):
    requests, stories = index(t["requests"]), index(t["stories"])
    candidates = group(t["candidates"], "request", requests)
    output, possible = [], {}
    for key, rows in candidates.items():
        require(len(rows) <= 3, "SHORTLIST_LIMIT")
        index(rows, "advocate")
        for r in rows:
            require(r["advocate"] in stories, "UNKNOWN_ADVOCATE")
            q, s = requests[key], stories[r["advocate"]]
            issues = [] if r["screened"] else ["SCREEN_CONFLICT"]
            if q["planned"] < cut:
                issues.append("PAST_REQUEST")
            same = all(s[k] == q[k] for k in ("market", "audience", "channel", "planned", "use_case", "language"))
            match = not issues and same and not r["conflict"] and r["points"] >= p["minimum_fit"]
            if match:
                possible.setdefault(key, []).append(r)
            output.append(finding(r["id"], issues, fit=match, aligned=same))
    by_id = index(t["candidates"])
    matches, points = choose(requests, possible)
    for row in output:
        item = by_id[row["id"]]
        row["values"]["chosen"] = matches.get(item["request"]) == item["advocate"]
    return output, dict(matched=len(matches), unfilled=len(requests) - len(matches),
                        total_points=points, viable=sum(map(len, possible.values())))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
