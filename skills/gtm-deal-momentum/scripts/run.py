"""Time-bounded buyer evidence and open-deal follow-up."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import days, finding, group, index, main, require

OWNER = "pipeline manager"
NEXT = "Confirm buyer activity, close changes and the next dated commitment on each flagged deal."


def evaluate(t, p, cut):
    deals = index(t["deals"])
    events = group(t["events"], "deal", deals)
    width = p["window_days"]
    result = []
    exposure = late = silent = cooling = immature = 0
    for key, deal in deals.items():
        age = days(deal["opened"], cut) + 1
        require(age > 0 and deal["close"] >= deal["opened"], "DEAL_CLOCK")
        recent, prior, people = [], [], set()
        internal = 0
        for event in events[key]:
            require(deal["opened"] <= event["occurred"] <= event["recorded"], "EVENT_CLOCK")
            buyer = event["kind"] in ("meeting", "reply")
            require(buyer == bool(event["person"]), "BUYER_REFERENCE")
            if event["recorded"] > cut:
                late += 1
                continue
            delay = days(event["occurred"], cut)
            if not buyer:
                internal += delay < width
            elif delay < width:
                recent.append(event["id"])
                people.add(event["person"])
            elif delay < width * 2:
                prior.append(event["id"])
        issues = []
        if age < width:
            immature += 1
        elif not recent:
            issues.append("QUIET")
            silent += 1
        if age >= 2 * width and len(recent) < len(prior):
            issues.append("COOLING")
            cooling += 1
        if not deal["next_step"] or deal["next_step"] < cut or deal["next_step"] > deal["close"]:
            issues.append("NEXT_STEP")
        if deal["pushes"] >= p["push_limit"] or deal["close"] < cut:
            issues.append("CLOSE_RISK")
        exposure += deal["amount_minor"] if issues else 0
        result.append(finding(key, issues, buyer_events=recent, prior_events=prior,
                              recent_buyers=len(people), recent_internal=internal,
                              full_window=age >= width, comparable=age >= width * 2,
                              amount_minor=deal["amount_minor"]))
    return result, dict(watch_minor=exposure, unavailable_events=late, quiet=silent,
                        cooling=cooling, immature=immature)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
