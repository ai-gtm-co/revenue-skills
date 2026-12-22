"""Account fit review. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group, require, days


def evaluate(t, p, cut):
    criteria = index(t["criteria"])
    total = sum(c["weight"] for c in criteria.values())
    require(total >= p["threshold"], "THRESHOLD")
    signals = group(t["signals"], "account", index(t["accounts"]))
    rows, fits = [], 0
    for account in t["accounts"]:
        facts = index(signals[account["id"]], "criterion")
        require(facts.keys() <= criteria.keys(), "UNKNOWN_CRITERION")
        floor, missing, blocked, required_gap = 0, [], account["excluded"], False
        for key, rule in criteria.items():
            fact = facts.get(key)
            require(not fact or fact["observed"] <= cut, "FUTURE_SIGNAL")
            if not fact or fact["matches"] is None or days(fact["observed"], cut) > p["max_age_days"]:
                missing.append((rule["weight"], key))
                required_gap |= rule["required"]
            elif fact["matches"]:
                floor += rule["weight"]
            elif rule["required"]:
                blocked = True
        ceiling = floor + sum(w for w, _ in missing)
        if blocked or ceiling < p["threshold"]:
            label = "EXCLUDED"
        elif floor >= p["threshold"] and not required_gap:
            label = "FIT"
        else:
            label = "UNRESOLVED"
        fits += int(label == "FIT")
        rows.append(finding(account["id"], ["MISSING_ATTRIBUTE"] if label == "UNRESOLVED" else [],
                            floor=floor, ceiling=ceiling, disposition=label,
                            verify_first=min(missing, key=lambda x: (not criteria[x[1]]["required"], -x[0], x[1]))[1]
                            if missing and label == "UNRESOLVED" else None))
    return rows, {"certain_fits": fits, "maximum_weight": total}


OWNER = 'the segment owner'
NEXT = 'Verify mandatory gaps first, then the highest-weight unresolved attribute in the account record.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
