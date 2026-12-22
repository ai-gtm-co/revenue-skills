"""Recurring revenue waterfall. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, bps, require


def evaluate(t, p, cut):
    require(p["opening_date"] < cut, "PERIOD")
    rows = []
    flows = dict(new=0, reactivated=0, expansion=0, contraction=0, churn=0, flat=0)
    opening = closing = retained = gross = 0
    for c in t["customers"]:
        a, b = c["opening"], c["closing"]
        if a is None or b is None or (a == 0 and b > 0 and c["prior_customer"] is None):
            rows.append(finding(c["id"], ["INCOMPLETE_HISTORY"]))
            continue
        if a == b:
            kind = "flat"
        elif not a:
            kind = "reactivated" if c["prior_customer"] else "new"
        elif not b:
            kind = "churn"
        else:
            kind = "expansion" if b > a else "contraction"
        opening += a
        closing += b
        gross += min(a, b)
        retained += b if a else 0
        flows[kind] += b - a
        rows.append(finding(c["id"], [], movement=kind, change_minor=b-a))
    if any(row["issues"] for row in rows):
        return rows, dict(nrr_bps=None, grr_bps=None, residual_minor=None)
    require(opening + sum(flows.values()) == closing, "WATERFALL")
    return rows, dict(opening_minor=opening, closing_minor=closing, movements_minor=flows,
                      gross_retained_minor=gross, net_retained_minor=retained,
                      nrr_bps=bps(retained, opening), grr_bps=bps(gross, opening), residual_minor=0)


OWNER = 'revenue analytics'
NEXT = 'Confirm the missing balance or customer history and rerun the complete opening cohort.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
