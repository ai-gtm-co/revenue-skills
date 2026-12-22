"""Reconcile an allowance and two marginal tiers from immutable usage events."""
from collections import defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, index, main, require

OWNER = "billing engineering"
NEXT = "Resolve conflicting usage IDs, then compare quantity and price separately on each subscription line."


def price(line, units):
    above = max(0, units - line["included"])
    first = min(above, line["tier_units"])
    extra = above - first
    return first, extra, first * line["unit_minor"] + extra * line["extra_minor"]


def evaluate(t, p, cut):
    require(p["start"] <= p["end"] <= cut, "OPEN_WINDOW")
    lines, seen = index(t["charges"]), set()
    stream, problems = defaultdict(list), defaultdict(set)
    for line in lines.values():
        pair = (line["account"], line["meter"])
        require(pair not in seen, "DUPLICATE_METER")
        seen.add(pair)
    for event in t["events"]:
        require(event["line"] in lines and event["occurred"] <= event["received"], "USAGE_REFERENCE")
        stream[event["producer"], event["event"]].append(event)
    quantities = defaultdict(int)
    repeated = late = outside = net = gross = 0
    for history in stream.values():
        known = [e for e in history if e["received"] <= cut]
        if not known:
            late += 1
            continue
        if len({(e["line"], e["occurred"], e["quantity"]) for e in known}) > 1:
            for e in known:
                problems[e["line"]].add("CONFLICTING_USAGE")
            continue
        item = known[0]
        repeated += len(known)-1
        if p["start"] <= item["occurred"] <= p["end"]:
            quantities[item["line"]] += item["quantity"]
        else:
            outside += 1
    reports = []
    for key, line in lines.items():
        if problems[key]:
            reports.append(finding(key, problems[key], due_minor=None, delta_minor=None))
            continue
        used = quantities[key]
        first, extra, cost = price(line, used)
        recorded = price(line, line["billed_units"])[2]
        quantity_gap = recorded - cost
        price_gap = line["billed_minor"] - recorded
        delta = quantity_gap + price_gap
        reasons = []
        if line["billed_units"] != used:
            reasons.append("QUANTITY")
        if price_gap:
            reasons.append("PRICE")
        net += delta
        gross += abs(delta)
        reports.append(finding(key, reasons, measured=used, billed_units=line["billed_units"],
                               included=line["included"], allowance_used=min(line["included"], used),
                               first_units=first, extra_units=extra, due_minor=cost,
                               billed_minor=line["billed_minor"], quantity_gap_minor=quantity_gap,
                               price_gap_minor=price_gap, delta_minor=delta))
    withheld = any(problems.values())
    return reports, dict(net_gap_minor=None if withheld else net, gross_gap_minor=None if withheld else gross,
                         deduplicated=repeated, unknown_at_cut=late, outside_window=outside)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
