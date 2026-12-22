"""Count shared recipients against one contact allowance."""
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, group, index, require, main

OWNER = "lifecycle operations"
NEXT = "Confirm membership permission, the remaining cap and the control assignment at the same cut."


def audience(t, cut):
    people = index(t["people"])
    campaigns = index(t["campaigns"])
    memberships = group(t["members"], "campaign", campaigns)
    require(memberships.keys() == campaigns.keys(), "EMPTY_AUDIENCE")
    balances = {k: max(0, x["cap"]-x["used"]) for k, x in people.items()}
    loads, reasons = {}, {}
    for k in campaigns:
        rates, errors = {}, []
        for member in memberships[k]:
            pid = member["person"]
            require(pid in people and pid not in rates, "AUDIENCE_MAP")
            rates[pid] = member["touches"]
            if people[pid]["holdout"]:
                errors.append("HOLDOUT")
            if not member["permitted"]:
                errors.append("SUPPRESSED")
            if not member["checked"] <= cut < member["valid_until"]:
                errors.append("PERMISSION_WINDOW")
            if rates[pid] > balances[pid]:
                errors.append("FREQUENCY_LIMIT")
        loads[k], reasons[k] = rates, errors
    return balances, loads, reasons


def evaluate(t, p, cut):
    balances, loads, reasons = audience(t, cut)
    uses, total = Counter(), Counter()
    for rates in loads.values():
        uses.update(rates.keys())
        total.update(rates)
    out = [finding(k, reasons[k], people=len(v), touches=sum(v.values()),
                   shared=sum(uses[person] > 1 for person in v)) for k, v in loads.items()]
    return out, dict(people=len(uses), shared_people=sum(v > 1 for v in uses.values()),
                     over_cap=sum(total[k] > balances[k] for k in total),
                     blocked=sum(bool(v) for v in reasons.values()))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
