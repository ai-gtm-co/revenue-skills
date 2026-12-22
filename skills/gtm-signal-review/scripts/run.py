"""Prioritize research using deduplicated, recency-weighted evidence."""
from collections import defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import days, finding, group, index, main, require

OWNER = "account research"
NEXT = "Confirm independent primary sources and inspect counterevidence before advancing the research queue."


def evaluate(t, p, cut):
    accounts, rules = index(t["accounts"]), index(t["rules"])
    observations = group(t["signals"], "account", accounts)
    reports = []
    supported = ignored = stale = late = fragile = 0
    for key in accounts:
        winners = defaultdict(dict)
        for row in observations[key]:
            require(row["rule"] in rules and row["occurred"] <= row["recorded"], "OBSERVATION")
            if row["recorded"] > cut:
                late += 1
                continue
            age = days(row["occurred"], cut)
            rule = rules[row["rule"]]
            points = rule["points"] >> (age // rule["half_life"])
            if age > p["max_age"] or not points:
                stale += 1
                continue
            cell = winners[row["origin"].casefold()]
            direction = rule["direction"]
            if direction in cell:
                ignored += 1
            if direction not in cell or points > cell[direction][0]:
                cell[direction] = (points, row["id"])
        totals, origins = defaultdict(int), 0
        contributions, selected = {}, []
        for origin, pair in sorted(winners.items()):
            origins += "positive" in pair
            for direction, (points, signal) in pair.items():
                totals[direction] += points
                selected.append(signal)
            contributions[origin] = pair.get("positive", (0,))[0] - pair.get("negative", (0,))[0]
        score = totals["positive"] - totals["negative"]
        reasons = []
        if origins < p["minimum_origins"]:
            reasons.append("NEEDS_CORROBORATION")
        if score < p["minimum_points"]:
            reasons.append("LOW_SIGNAL")
        loss = max([0, *contributions.values()])
        robust = not reasons and origins > p["minimum_origins"] and score - loss >= p["minimum_points"]
        supported += not reasons
        fragile += not reasons and not robust
        reports.append(finding(key, reasons, selected=sorted(selected), positive=totals["positive"],
                               contrary=totals["negative"], origins=origins, score=score,
                               stressed_score=score-loss, survives_removal=robust))
    return reports, dict(supported=supported, fragile=fragile, repeated=ignored, expired=stale, unavailable=late)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
