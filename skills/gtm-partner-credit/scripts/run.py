"""Partner registration and credit. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group, require, allocate, Counter


def evaluate(t, p, cut):
    deals = index(t["deals"])
    registrations = group(t["registrations"], "deal", deals)
    claims = group(t["claims"], "deal", deals)
    rows, held, credited = [], 0, 0
    for key, deal in deals.items():
        require(deal["closed"] <= cut, "CLOSE_DATE")
        valid = Counter(r["partner"] for r in registrations[key] if r["approved"]
                        and r["start"] <= deal["closed"] <= r["end"])
        weights = {c["partner"]: c["share_bps"] for c in claims[key]}
        issues = []
        if len(weights) != len(claims[key]) or sum(weights.values()) != 10000 or not all(weights.values()):
            issues.append("SPLIT")
        if any(valid[k] != 1 for k in weights):
            issues.append("REGISTRATION")
        credit = {} if issues else allocate(deal["pool"], weights)
        held += deal["pool"] if issues else 0
        credited += sum(credit.values())
        rows.append(finding(key, issues, pool_minor=deal["pool"], credits_minor=credit))
    base = sum(d["pool"] for d in deals.values())
    require(base == held + credited, "IMBALANCE")
    return rows, dict(pool_minor=base, held_minor=held, credited_minor=credited, residual_minor=base-held-credited)


OWNER = 'channel operations'
NEXT = 'Resolve the conflicting registration or split with the channel owner before assigning credit.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
