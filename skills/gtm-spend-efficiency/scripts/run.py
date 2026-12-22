"""Acquisition cost by cohort. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group, require, rounded, days


def evaluate(t, p, cut):
    wins = group(t["wins"], "cohort", index(t["cohorts"]))
    require(1 <= p["horizon_days"] <= 3650, "HORIZON")
    seen, rows = set(), []
    mature = count = early = 0
    for cohort in t["cohorts"]:
        start, spend = cohort["start"], cohort["spend"]
        pair = (cohort["channel"], start)
        require(pair not in seen and start <= cut, "COHORT")
        seen.add(pair)
        dates = [w["won"] for w in wins[cohort["id"]]]
        require(all(start <= d <= cut for d in dates), "WIN_DATE")
        n = sum(days(start, d) < p["horizon_days"] for d in dates)
        complete = days(start, cut) >= p["horizon_days"]
        if complete:
            mature += spend
            count += n
        else:
            early += spend
        issues = ["IMMATURE"] if not complete else ([] if n else ["NO_WINS"])
        rows.append(finding(cohort["id"], issues, mature=complete, wins=n,
                            cac_minor=rounded(spend, n) if complete and n else None))
    return rows, dict(mature_spend_minor=mature, wins=count, immature_minor=early,
                      mature_cac_minor=rounded(mature, count) if count else None)


OWNER = 'growth operations'
NEXT = 'Reconcile included costs and wait for the same observation horizon before comparing channels.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
