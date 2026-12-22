"""Size CRM repair work without counting one account for every failed rule."""
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import bps, days, finding, group, index, main

OWNER = "data steward"
NEXT = "Confirm duplicate clusters first, then repair incomplete, unmapped or stale attributes."


def evaluate(t, p, cut):
    owners, segments = index(t["owners"]), index(t["segments"])
    clusters = group([dict(id=x["id"], key=x["external"].casefold()) for x in t["accounts"]
                      if x["external"]], "key")
    results, tests = [], Counter()
    risk = missing = 0
    for item in t["accounts"]:
        key = item["external"]
        siblings = clusters[key.casefold()] if key else []
        absent = [k for k in ("external", "area", "owner", "segment") if not item[k]]
        missing += len(absent)
        age = days(item["updated"], cut)
        owner, segment = owners.get(item["owner"]), segments.get(item["segment"])
        criteria = dict(IDENTITY=bool(key) and len(siblings) == 1, COMPLETE=not absent,
                        COVERAGE=bool(owner and owner["active"] and owner["area"] == item["area"]),
                        SEGMENT=bool(segment and segment["enabled"]),
                        TIMELINE=age >= 0, FRESH=age <= p["max_age_days"] and age >= 0)
        issues = [k for k, passed in criteria.items() if not passed]
        tests.update(criteria)
        if issues:
            risk += item["amount_minor"]
        results.append(finding(item["id"], issues, missing=absent, age_days=age,
                               duplicate_group=sorted(x["id"] for x in siblings) if len(siblings) > 1 else [],
                               first_repair=issues[0] if issues else None,
                               exposure_minor=item["amount_minor"]))
    queue = sorted((r for r in results if r["issues"]),
                   key=lambda r: (r["values"]["first_repair"] != "IDENTITY",
                                  -r["values"]["exposure_minor"], r["id"]))
    for rank, record in enumerate(queue, 1):
        record["values"]["rank"] = rank
    n = len(results)
    return results, dict(at_risk_minor=risk, missing_cells=missing,
                         duplicate_groups=sum(len(v) > 1 for v in clusters.values()),
                         clean_bps=bps(n - len(queue), n), **{k.lower()+"_bps": bps(v, n) for k,v in tests.items()})


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
