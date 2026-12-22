"""Price a greedy choice and the cost of keeping approvals."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, group, index, require, main

OWNER = "presales manager"
NEXT = "Confirm both the previous revision and current eligibility before preserving any proposed assignment."


def allocate_routes(routes, allowed):
    jobs = group(routes, "request")
    require(0 < len(jobs) <= 8 and all(len(x) <= 3 for x in jobs.values()), "MATCHING_BOUND")
    require(len({(r["request"], r["slot"]) for r in routes}) == len(routes), "DUPLICATE_ROUTE")
    old = [r for r in routes if r["prior_revision"] is not None]
    require(all(len({r[k] for r in old}) == len(old) for k in ("slot", "request")), "PRIOR_COLLISION")
    current = {r["id"] for r in old if r["prior_revision"] == r["revision"]} & allowed
    eligible = [r for r in routes if r["id"] in allowed]
    ordered = sorted(jobs)
    alternatives = group(eligible, "request")
    best = keep = None
    ties = count = 0
    forced = {}
    prior = {r["id"] for r in old}

    def choose(i, used, ids, value):
        nonlocal best, keep, ties, count
        if i == len(ordered):
            count += 1
            retained = len(ids & current)
            key = (-value, -retained, len(ids)-retained, sorted(ids))
            if best is None or key[0] < best[0]:
                ties = 0
            if best is None or key[0] <= best[0]:
                ties += 1
            best = key if best is None else min(key, best)
            if prior and prior <= current and prior <= ids:
                keep = value if keep is None else max(keep, value)
            for route in ids:
                forced[route] = max(value, forced.get(route, 0))
            return
        choose(i+1, used, ids, value)
        for r in alternatives[ordered[i]]:
            if r["slot"] not in used:
                choose(i+1, used | {r["slot"]}, ids | {r["id"]}, value+r["value_minor"])

    choose(0, set(), set(), 0)
    used, done, greedy = set(), set(), set()
    total = 0
    for r in sorted(eligible, key=lambda x: (-x["value_minor"], x["id"])):
        if r["value_minor"] and r["slot"] not in used and r["request"] not in done:
            greedy.add(r["id"])
            used.add(r["slot"])
            done.add(r["request"])
            total += r["value_minor"]
    maximum = -best[0]
    result = dict(best_minor=maximum, greedy_minor=total, greedy_gap_minor=maximum-total,
                  prior_cost_minor=maximum-keep if keep is not None else None, tied_sets=ties,
                  legal_sets=count, scheduled=len(best[3]), retained=-best[1])
    return set(best[3]), greedy, forced, result


def evaluate(t, p, cut):
    routes = t["routes"]
    chosen, greedy, forced, metrics = allocate_routes(routes, set(index(routes)))
    out = []
    for r in routes:
        key = r["id"]
        stale = r["prior_revision"] is not None and r["prior_revision"] != r["revision"]
        out.append(finding(key, ["STALE_APPROVAL"] if stale else [], selected=key in chosen,
                           greedy=key in greedy, forced_cost_minor=metrics["best_minor"]-forced[key],
                           retained=key in chosen and r["prior_revision"] == r["revision"]))
    return out, metrics


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
