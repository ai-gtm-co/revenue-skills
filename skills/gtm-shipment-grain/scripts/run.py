"""Reconcile split shipments against promised quantities."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require, index, group, bps

OWNER = "Fulfillment operations"
NEXT = "Reconcile the manifest with promised units and check the split and shared dispatch allocations at the affected hub."


def evaluate(t, p, cut):
    require(p["close_min"] <= p["cut_min"], "REVERSED_CUTS")
    lanes, jobs = index(t["lanes"]), index(t["jobs"])
    index(t["lanes"], "hub")
    roster = group(t["jobs"], "lane", lanes)
    lines = group(t["allocations"], "job", jobs)
    shipments, out = {}, []
    for lane in lanes:
        require(roster[lane], "EMPTY_LANE")
        issues, seen, done, partial, quantity, demand = [], set(), 0, 0, 0, 0
        for job in roster[lane]:
            filled, packages = 0, set()
            for a in lines[job["id"]]:
                if a["known_min"] > p["cut_min"] or a["dispatched_min"] >= p["close_min"]:
                    continue
                key = a["shipment"]
                identity = lane, a["dispatched_min"], a["known_min"]
                require(shipments.setdefault(key, identity) == identity, "SHIPMENT_SCOPE")
                if key in packages or not a["verified"] or a["known_min"] < a["dispatched_min"]:
                    issues.append("CHECK_ALLOCATION")
                packages.add(key)
                seen.add(key)
                filled += a["units"]
            if filled > job["units"]:
                issues.append("OVER_SUPPLIED")
            done += filled == job["units"]
            partial += 0 < filled < job["units"]
            quantity += filled
            demand += job["units"]
        rate = bps(quantity, demand)
        facts = dict(shipments=len(seen), completed=done, partial=partial, remaining_units=demand-quantity,
                     open_jobs=len(roster[lane])-done, fill_bps=rate, below=rate < p["min_fill_bps"])
        out.append(finding(lane, issues, **({k: None for k in facts} if issues else facts)))
    def total(k):
        return None if any(x["issues"] for x in out) else sum(x["values"][k] for x in out)
    return out, dict(shipments=total("shipments"), jobs=total("completed"),
                     partial=total("partial"), remaining_units=total("remaining_units"))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
