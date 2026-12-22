"""Check the right price phase, authority and margin floor."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, index, require, main

OWNER = "deal desk"
NEXT = "Confirm the renewal phase, grant dates and minimum contribution with the deal desk."


def evaluate(t, p, cut):
    offers = index(t["offers"])
    require(offers.keys() == index(t["contracts"]).keys(), "RENEWAL_MAP")
    out = []
    for r in t["contracts"]:
        offer = offers[r["id"]]
        standard, cost = r["standard_minor"], r["service_minor"]
        fraction = 10000 - r["margin_bps"]
        threshold = max(1, r["floor_minor"], (cost*10000 + fraction-1)//fraction)
        maximum = min(standard*offer["cap_bps"]//10000, standard-threshold)
        net = standard-offer["concession_minor"]
        issues = []
        if offer["phase"] != r["phase"]:
            issues.append("DIFFERENT_PHASE")
        if offer["withdrawn"] or not offer["issued"] <= cut <= r["renews"] < offer["expires"]:
            issues.append("AUTHORITY_WINDOW")
        room = maximum-offer["concession_minor"] if not issues and maximum >= 0 else None
        if maximum < 0:
            issues.append("BASELINE_INFEASIBLE")
        if offer["concession_minor"] > maximum:
            issues.append("PRICE_LIMIT")
        out.append(finding(r["id"], issues, headroom_minor=room, minimum_price_minor=threshold,
                           price_minor=net, maximum_minor=maximum if maximum >= 0 else None))
    clean = [r for r in out if not r["issues"]]
    return out, dict(blocked=len(out)-len(clean), reviewed=len(clean),
                     headroom_minor=sum(r["values"]["headroom_minor"] for r in clean) if clean else None)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
