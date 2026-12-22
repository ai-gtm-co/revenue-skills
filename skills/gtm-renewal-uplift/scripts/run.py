"""Price the discount given to accounts that would stay."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, require, rounded, main

OWNER = "customer success finance"
NEXT = "Review the baseline, two contemporaneous scenario rates and age of the evidence."


def evaluate(t, p, cut):
    require(p["scenario_a"] != p["scenario_b"], "SCENARIO_ID")
    out = []
    for r in t["renewals"]:
        m = r["standard_minor"]-r["service_minor"]
        discounted = m-r["concession_minor"]
        issues = []
        if not r["measured_on"] <= cut < r["valid_until"]:
            issues.append("RATE_WINDOW")
        if discounted <= 0:
            issues.append("NONPOSITIVE_MARGIN")
        if issues:
            out.append(finding(r["id"], issues, base_minor=None, a_minor=None, b_minor=None,
                               threshold_bps=None, baseline_discount_minor=None))
            continue
        base = rounded(m*r["base_bps"], 10000)
        a, b = (rounded(discounted*r[k], 10000) for k in ("a_bps", "b_bps"))
        threshold = (m*r["base_bps"])//discounted + 1
        out.append(finding(r["id"], [], base_minor=base, a_minor=a, b_minor=b,
                           delta_a_minor=a-base, delta_b_minor=b-base,
                           threshold_bps=threshold if threshold <= 10000 else None,
                           baseline_discount_minor=rounded(r["concession_minor"]*r["base_bps"], 10000)))
    known = [r["values"] for r in out if not r["issues"]]
    return out, dict(unpriced=len(out)-len(known),
                     downside_accounts=sum(min(r["delta_a_minor"], r["delta_b_minor"]) < 0 for r in known),
                     baseline_discount_minor=sum(r["baseline_discount_minor"] for r in known) if known else None)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
