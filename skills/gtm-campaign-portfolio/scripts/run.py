"""Compare indivisible campaign bundles under one budget."""
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, index, main

OWNER = "growth finance"
NEXT = "Confirm the package economics, common baseline and shared spend ceiling before comparing plans."


def portfolios(rows, ceiling, allowed, loads=None, limits=None):
    # One pass over all subsets. A shared cap can bind three campaigns even if every pair fits.
    loads = loads or {}
    limits = limits or {}
    active = [r for r in rows if r["id"] in allowed and r["confirmed"]]
    proposed = sorted(r["id"] for r in rows if r["proposed"])
    options = []
    for mask in range(1 << len(active)):
        plan = [r for i, r in enumerate(active) if mask & (1 << i)]
        if len({r["lane"] for r in plan}) != len(plan):
            continue
        spend = sum(r["spend_minor"] for r in plan)
        value = sum(r["benefit_minor"] for r in plan) - spend
        ids = sorted(r["id"] for r in plan)
        touches = Counter()
        for k in ids:
            touches.update(loads.get(k, {}))
        if all(n <= limits[person] for person, n in touches.items()):
            options.append((-value, spend, len(ids), ids))
    feasible = [x for x in options if x[1] <= ceiling]
    objective, cost, _, best = min(feasible)
    next_cost = min((x[1] for x in options if x[0] < objective), default=None)
    manual = next((x for x in feasible if x[3] == proposed), None)
    forced = {}
    for row in feasible:
        for k in row[3]:
            forced[k] = min(row[0]-objective, forced.get(k, row[0]-objective))
    metrics = dict(best_net_minor=-objective, spend_minor=cost, unused_minor=ceiling-cost,
                   extra_budget_minor=next_cost-ceiling if next_cost is not None else None,
                   proposed_gap_minor=manual[0]-objective if manual else None,
                   tied_sets=sum(x[0] == objective for x in feasible), feasible_sets=len(feasible))
    return best, forced, metrics


def evaluate(t, p, cut):
    rows = t["packages"]
    selected, forced, metrics = portfolios(rows, p["ceiling_minor"], set(index(rows)))
    outcomes = []
    for row in rows:
        key = row["id"]
        issues = [] if row["confirmed"] else ["ECONOMICS_UNCONFIRMED"]
        if row["proposed"] and metrics["proposed_gap_minor"] is None:
            issues.append("INFEASIBLE_PROPOSAL")
        outcomes.append(finding(key, issues, selected=key in selected, forced_cost_minor=forced.get(key),
                                net_minor=row["benefit_minor"]-row["spend_minor"] if row["confirmed"] else None))
    return outcomes, metrics


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
