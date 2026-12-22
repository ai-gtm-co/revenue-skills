"""Compare the best weighted offer set with the best downside."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, index, require, rounded, main

OWNER = "retention lead"
NEXT = "Verify the common scenario definitions, funded concession ceiling and available review slots."


def alternatives(offers, p, allowed):
    require(p["scenario_a"] != p["scenario_b"], "SCENARIO_ID")
    rows = [r for r in offers if r["confirmed"] and r["id"] in allowed]
    weight = p["weight_a_bps"]
    feasible = []
    for mask in range(1 << len(rows)):
        if mask.bit_count() > p["review_slots"]:
            continue
        bundle = [x for i, x in enumerate(rows) if mask & (1 << i)]
        spend = sum(x["concession_minor"] for x in bundle)
        if spend > p["budget_minor"]:
            continue
        a, b = [sum(x[k]-x["base_minor"] for x in bundle) for k in ("a_minor", "b_minor")]
        mean = a*weight + b*(10000-weight)
        ids = tuple(sorted(x["id"] for x in bundle))
        feasible.append((min(a, b), mean, spend, len(ids), ids, a, b))
    robust = min(feasible, key=lambda x: (-x[0], -x[1], *x[2:5]))
    weighted = min(feasible, key=lambda x: (-x[1], -x[0], *x[2:5]))
    metrics = dict(eligible=len(rows), feasible_sets=len(feasible), protected_floor_minor=robust[0],
                   protected_mean_minor=rounded(robust[1], 10000), protected_spend_minor=robust[2],
                   protected_a_minor=robust[5], protected_b_minor=robust[6],
                   weighted_mean_minor=rounded(weighted[1], 10000), weighted_floor_minor=weighted[0],
                   weighted_a_minor=weighted[5], weighted_b_minor=weighted[6], weighted_spend_minor=weighted[2],
                   protection_cost_minor=rounded(weighted[1]-robust[1], 10000))
    return set(robust[4]), set(weighted[4]), metrics


def evaluate(t, p, cut):
    rows = t["offers"]
    protected, weighted, values = alternatives(rows, p, set(index(rows)))
    out = []
    for r in rows:
        key = r["id"]
        out.append(finding(key, [] if r["confirmed"] else ["SCENARIO_UNCONFIRMED"],
                           protected=key in protected, weighted=key in weighted,
                           delta_a_minor=r["a_minor"]-r["base_minor"] if r["confirmed"] else None,
                           delta_b_minor=r["b_minor"]-r["base_minor"] if r["confirmed"] else None))
    return out, values


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
