"""Replay enrichment on declared observations, stopping at the first verified hit."""
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import days, finding, index, main, require

OWNER = "enrichment operations"
NEXT = "Check the first uncovered priority account and compare incremental yield before changing provider order."


def simulate(t, p, cut, order, evidence):
    available = p["budget"]
    providers = sorted(t["providers"], key=lambda row: row[order])
    require(providers and len(index(providers, order)) == len(providers), "ORDER")
    outcomes = {}
    ranks = [dict(rank=r[order], attempts=0, verified=0, credits=0, blocked=0) for r in providers]
    for row in sorted(t["accounts"], key=lambda r: (-r["priority"], r["id"])):
        history, spent, blocked = [], 0, None
        require(not row["verified"] or row["verified"] <= cut, "FUTURE_VERIFICATION")
        if not row["eligible"]:
            state = "EXCLUDED"
        elif row["verified"] and days(row["verified"], cut) <= p["fresh_days"]:
            state = "CURRENT"
        else:
            state = "MISS"
            for vendor, stats in zip(providers, ranks):
                cost = vendor["credits"]
                if available < cost:
                    state = "BUDGET"
                    blocked = dict(provider=vendor["id"], available=available, shortfall=cost-available)
                    stats["blocked"] += 1
                    break
                observed = evidence.get((row["id"], vendor["id"]))
                require(observed and 0 <= days(observed["checked"], cut) <= p["fresh_days"], "MISSING_EVIDENCE")
                spent += cost
                available -= cost
                state = observed["outcome"].upper()
                stats["attempts"] += 1
                stats["verified"] += state == "VERIFIED"
                stats["credits"] += cost
                history.append(dict(provider=vendor["id"], credits=cost, outcome=state))
                if state != "MISS":
                    break
        outcomes[row["id"]] = dict(state=state, spent=spent, steps=history, blocked=blocked)
    require(sum(row["credits"] for row in ranks) + available == p["budget"], "CREDIT_BRIDGE")
    return outcomes, p["budget"] - available, ranks


def evaluate(t, p, cut):
    accounts, providers = index(t["accounts"]), index(t["providers"])
    evidence = {}
    for obs in t["results"]:
        pair = (obs["account"], obs["provider"])
        require(pair not in evidence and pair[0] in accounts and pair[1] in providers, "LOOKUP_SCOPE")
        evidence[pair] = obs
    old, a, first_ranks = simulate(t, p, cut, "baseline", evidence)
    new, b, second_ranks = simulate(t, p, cut, "proposal", evidence)
    result = []
    states = Counter()
    for key, last in new.items():
        first = old[key]
        states[last["state"]] += 1
        issues = [] if last["state"] in ("CURRENT", "VERIFIED", "EXCLUDED") else [last["state"]]
        result.append(finding(key, issues, baseline=first, proposal=last, delta_credits=last["spent"]-first["spent"]))
    gained = sum(old[k]["state"] != "VERIFIED" and new[k]["state"] == "VERIFIED" for k in new)
    lost = sum(old[k]["state"] == "VERIFIED" and new[k]["state"] != "VERIFIED" for k in new)
    return result, dict(gained=gained, lost=lost, baseline_ranks=first_ranks, proposed_ranks=second_ranks,
                        baseline_credits=a, proposed_credits=b, remaining=p["budget"]-b,
                        baseline_hits=sum(r["state"] == "VERIFIED" for r in old.values()),
                        proposed_hits=states["VERIFIED"], excluded=states["EXCLUDED"], current=states["CURRENT"])


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
