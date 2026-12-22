"""Price the work that remains after automation."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, main, require, rounded

OWNER = "operations finance"
NEXT = "Confirm repair time on slow exceptions, the realizable capacity and the full recurring charge."


def evaluate(t, p, cut):
    lanes = t["lanes"]
    require(lanes and sum(r["monthly"] for r in lanes), "NO_VOLUME")
    scale = 3600 * 10000
    nets = [-p["monthly_fixed_minor"]*scale] * 2
    verified = all(r["verified"] for r in lanes)
    results = []
    for lane in lanes:
        gain = lane["before_s"]-lane["after_s"]-lane["repair_s"]
        credit = p["realization_bps"] if gain > 0 else 10000
        value = gain * credit * p["hour_minor"] - scale * lane["extra_minor"]
        n = lane["monthly"]
        low = n * p["volume_bps"] // 10000
        nets[0] += value * n
        nets[1] += value * low
        results.append(finding(lane["id"], [] if lane["verified"] else ["FOLLOWUP_REQUIRED"],
                               monthly=n, downside_count=low, seconds_saved_per_entry=gain,
                               contribution_minor=rounded(value*n, scale) if lane["verified"] else None))
    setup = p["setup_minor"]*scale

    def months(net):
        if not verified or net <= 0:
            return None
        return (setup+net-1)//net

    if verified:
        for row in results:
            if nets[0] <= 0 or nets[0]*p["months"] < setup:
                row["issues"].append("PLAN_UNRECOVERED")
            if nets[1] <= 0 or nets[1]*p["months"] < setup:
                row["issues"].append("DOWNSIDE_UNRECOVERED")
            row["issues"].sort()
    a, b = nets
    return results, dict(monthly_net_minor=rounded(a, scale) if verified else None,
                         downside_net_minor=rounded(b, scale) if verified else None,
                         term_net_minor=rounded(a*p["months"]-setup, scale) if verified else None,
                         payback_months=months(a), downside_payback_months=months(b))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
