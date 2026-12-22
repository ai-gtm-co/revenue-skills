"""Metric definition bridge. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, bps, require


def evaluate(t, p, cut):
    cells = {}
    seen = set()
    for r in t["observations"]:
        key = (r["period"], r["unit"])
        require(key not in seen, "DUPLICATE_GRAIN")
        seen.add(key)
        for rule in ("old", "new"):
            require(not r[rule+"_win"] or r[rule+"_in"], "OUTSIDE_DENOMINATOR")
    for period in ("prior", "current"):
        group_rows = [r for r in t["observations"] if r["period"] == period]
        for rule in ("old", "new"):
            n = sum(r[rule+"_in"] for r in group_rows)
            wins = sum(r[rule+"_win"] for r in group_rows)
            cells[period+"_"+rule] = dict(wins=wins, eligible=n, rate_bps=bps(wins, n))
    a, b, c, d = (cell["rate_bps"] for cell in cells.values())
    if None in (a, b, c, d):
        return [finding("comparison", ["EMPTY_DENOMINATOR"], cells=cells)], dict(headline_bps=None)
    effect, performance = b - a, d - b
    require(effect + performance == d - a, "BRIDGE")
    flagged = max(abs(effect), abs(d - c)) > p["material_bps"]
    return [finding("comparison", ["DEFINITION_BREAK"] if flagged else [], cells=cells)], dict(
        headline_bps=d-a, performance_bps=performance, definition_bps=effect, prior_rule_bps=c-a,
        current_definition_bps=d-c, interaction_bps=performance-(c-a), residual_bps=0)


OWNER = 'the metric steward'
NEXT = 'Reconcile both denominators with the reporting owner and record when each definition changed.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
