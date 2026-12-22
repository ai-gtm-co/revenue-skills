"""Distinguish a changed question, body, parser or reader from a reusable draft."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require, index, days

OWNER = "sales enablement"
NEXT = "Confirm the current edition, authorized audience, reviewed question and exact anchor before considering reuse."


def evaluate(t, p, cut):
    earlier, current = index(t["drafts"]), index(t["current"])
    require(earlier.keys() == current.keys(), "MISSING_DRAFT")
    output = []
    for key, r in current.items():
        old = earlier[key]
        issues = []
        if not old["confirmed"] or old["checked"] > cut:
            issues.append("CHECK_PRIOR_REVIEW")
        changed = {k for k in r if old[k] != r[k]}
        age = days(old["checked"], cut)
        action = ("CHECK" if issues else "REWRITE" if changed - {"rule", "quote_hash"} else
                  "REPARSE" if "rule" in changed else "RECITE" if changed or age >= p["max_days"] else "REUSE")
        output.append(finding(key, issues, action=action, age_days=age if age >= 0 else None,
                              body_change="body_hash" in changed, rule_change="rule" in changed))
    actions = [r["values"]["action"] for r in output]
    return output, dict(reusable=actions.count("REUSE"), reparse=actions.count("REPARSE"),
                        rewrite=actions.count("REWRITE"), recite=actions.count("RECITE"),
                        unknown=actions.count("CHECK"))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
