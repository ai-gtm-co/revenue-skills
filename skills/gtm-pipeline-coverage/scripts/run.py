"""Pipeline coverage stress test. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group, bps, require


def evaluate(t, p, cut):
    require(p["period_end"] >= cut, "CLOSED_PERIOD")
    grouped = group(t["deals"], "team", index(t["teams"]))
    rows, remaining, shortfall, excluded = [], 0, 0, 0
    for team in t["teams"]:
        need = max(0, team["target"] - team["booked"])
        all_deals = grouped[team["id"]]
        valid = [d for d in all_deals if d["supported"] and cut <= d["close"] <= p["period_end"]]
        top = min(valid, key=lambda d: (-d["amount"], d["id"]), default=None)
        total = sum(d["amount"] for d in valid)
        outside = sum(d["amount"] for d in all_deals) - total
        stressed = total - (top["amount"] if top else 0)
        required = (need * p["required_bps"] + 9999) // 10000
        gap = max(0, required - stressed)
        remaining += need
        shortfall += gap
        excluded += outside
        issues = ["INSUFFICIENT_PIPELINE"] if total < required else (["DEPENDENT_ON_TOP_DEAL"] if gap else [])
        rows.append(finding(team["id"], issues, remaining_minor=need, surplus_minor=max(0, team["booked"]-team["target"]),
                            eligible_minor=total, largest=top["id"] if top else None, excluded_minor=outside,
                            coverage_bps=bps(total, need), downside_bps=bps(stressed, need), downside_gap_minor=gap))
    return rows, dict(remaining_minor=remaining, downside_gap_minor=shortfall, excluded_minor=excluded)


OWNER = 'the forecasting lead'
NEXT = 'Check the largest dependency and the close-date evidence with the team before changing the forecast.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
