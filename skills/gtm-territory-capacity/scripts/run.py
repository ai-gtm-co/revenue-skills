"""Territory workload and ramp. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group


def evaluate(t, p, cut):
    zones = index(t["territories"])
    seats = group(t["seats"], "territory", zones)
    accounts = group(t["accounts"], "territory", zones)
    rows, gap, spare, over = [], 0, 0, 0
    for key in zones:
        free = [r["scheduled"] * r["ramp_bps"] // 10000 - r["reserved"] for r in seats[key]]
        available = sum(max(v, 0) for v in free)
        excess = sum(max(-v, 0) for v in free)
        demand = sum(a["touches"] * a["minutes"] for a in accounts[key])
        shortfall = max(0, demand - available)
        gap += shortfall
        over += excess
        spare += max(0, available - demand)
        issues = ["CAPACITY_GAP"] if shortfall else []
        if excess:
            issues.append("OVERCOMMITTED")
        rows.append(finding(key, issues, effective_minutes=available, demand_minutes=demand,
                            gap_minutes=shortfall, reserved_excess=excess, accounts=len(accounts[key])))
    return rows, dict(shortfall_minutes=gap, spare_minutes=spare, overcommitted_minutes=over)


OWNER = 'revenue planning'
NEXT = 'Review account service requirements and protected commitments with the territory owner.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
