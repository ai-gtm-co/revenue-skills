"""Review a claim register using knowledge time, revision and independent origin."""
from collections import defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, group, index, main, require

OWNER = "commercial evidence steward"
NEXT = "Ask the claim owner for current independent proof. Keep unresolved contradictions out of the draft."


def evaluate(t, p, cut):
    claims = index(t["claims"])
    by_claim = group(t["evidence"], "claim", claims)
    reports = []
    expired = late = disputed = short = 0
    for key, claim in claims.items():
        known = defaultdict(list)
        for row in by_claim[key]:
            require(row["observed"] <= min(row["recorded"], row["through"]), "EVIDENCE_CLOCK")
            if row["recorded"] > cut:
                late += 1
            elif row["revision"] == claim["revision"]:
                known[row["origin"].casefold()].append(row)
        active, contested, refresh, problems = [], [], [], []
        for origin, history in sorted(known.items()):
            latest = max(item["observed"] for item in history)
            current = [r for r in history if r["observed"] == latest]
            stances = {item["stance"] for item in current}
            if len(stances) != 1:
                problems.append("CONFLICTING_SOURCE")
                contested.append(origin)
            elif "withdrawn" in stances:
                continue
            elif min(r["through"] for r in current) < cut:
                expired += 1
            elif "disputes" in stances:
                contested.append(origin)
                problems.append("DISPUTED")
            else:
                active.append(origin)
                refresh.append(min(r["through"] for r in current))
        missing = max(0, claim["quorum"] - len(active))
        if missing:
            problems.append("NEEDS_PROOF")
        short += missing
        disputed += bool(contested)
        reports.append(finding(key, problems, owner=claim["owner"], revision=claim["revision"],
                               origins=active, disputes=contested, missing=missing,
                               review_by=min(refresh, default=None)))
    return reports, dict(short_sources=short, expired_origins=expired,
                         disputed=disputed, unavailable=late)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
