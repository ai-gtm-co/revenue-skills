"""Reconcile a CRM readback by target identity, revision and protected fields."""
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, index, main

OWNER = "cutover manager"
NEXT = "Freeze cutover and investigate field drift and protected preferences with the destination owner."
RANK = {"deny": 0, "unknown": 1, "allow": 2}


def evaluate(t, p, cut):
    expected, actual = index(t["planned"]), index(t["readback"])
    counts = [Counter(x["external"].casefold() for x in values.values()) for values in (expected, actual)]
    aliases = [Counter(k.casefold() for k in values) for values in (expected, actual)]
    results = []
    gap = net = expansions = 0
    for target in sorted(expected.keys() | actual.keys()):
        left, right = expected.get(target), actual.get(target)
        reasons, changed = [], []
        if not left or not right:
            reasons.append("UNEXPECTED" if not left else "MISSING")
        else:
            changed = sorted(k for k in left if left[k] != right[k])
            if changed:
                reasons.append("FIELD_DRIFT")
            if RANK[left["permission"]] < RANK[right["permission"]]:
                reasons.append("PERMISSION_EXPANDED")
                expansions += 1
        for i, row in enumerate((left, right)):
            if row and (counts[i][row["external"].casefold()] > 1 or aliases[i][target.casefold()] > 1):
                reasons.append("AMBIGUOUS_IDENTITY")
            if row and row["updated"] > cut:
                reasons.append("FUTURE_IMAGE")
        delta = (right or {}).get("amount_minor", 0) - (left or {}).get("amount_minor", 0)
        gap += abs(delta)
        net += delta
        results.append(finding(target, reasons, changed=changed, delta_minor=delta,
                               planned_version=left and left["version"], actual_version=right and right["version"]))
    return results, dict(net_gap_minor=net, absolute_gap_minor=gap, permission_expansions=expansions,
                         missing=len(expected.keys() - actual.keys()), unexpected=len(actual.keys() - expected.keys()),
                         matched=sum(not r["issues"] for r in results))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
