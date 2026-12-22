"""Recover only the CRM changes visible at forecast time."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require, index, group

OWNER = "CRM data stewardship"
NEXT = "Verify the source versions and warehouse receipts, then compare the original meeting snapshot with the backdated history."


def select(rows, business, receipt):
    pool = (x for x in rows if x["effective_min"] <= business and x["known_min"] <= receipt)
    return max(pool, key=lambda x: (x["effective_min"], x["sequence"]), default=None)


def evaluate(t, p, cut):
    deals = index(t["deals"])
    index(t["deals"], "opportunity")
    history = group(t["history"], "deal", deals)
    freeze, now = p["freeze_min"], p["cut_min"]
    require(freeze <= now, "REVERSED_CUTS")
    out = []
    for key in deals:
        visible = [x for x in history[key] if x["known_min"] <= now]
        index(visible, "sequence")
        versions = [select(visible, b, a) for b, a in ((freeze, freeze), (freeze, now), (now, now))]
        issues = ["UNVERIFIED_VERSION"] if any(x and not x["verified"] for x in versions) else []
        a, b, c = [x["id"] if x and not issues else None for x in versions]
        out.append(finding(key, issues, frozen=a, corrected=b, latest=c))
    facts = [x["values"] for x in out if not x["issues"]]
    return out, dict(backdated=sum(x["frozen"] != x["corrected"] for x in facts),
                     missing=sum(x["frozen"] is None for x in facts),
                     subsequent=sum(x["corrected"] != x["latest"] for x in facts))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
