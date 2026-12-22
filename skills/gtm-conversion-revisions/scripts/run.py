"""Replay replacements and retractions against original value."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require, index, group

OWNER = "Marketing analytics"
NEXT = "Get the missing receipt for each revision and reconcile both the active count and the signed value change."


def at(row, changes, minute, issues):
    visible = sorted((x for x in changes if x["known_min"] <= minute), key=lambda x: x["version"])
    if row["first_min"] > minute:
        if visible:
            issues.append("ORIGINAL_MISSING")
        return 0, False, "unseen"
    value, active, kind = row["original_minor"], True, "original"
    last = row["occurred_min"]
    for version, item in enumerate(visible, 1):
        if not item["verified"] or item["version"] != version or not active:
            issues.append("CHECK_SEQUENCE")
        if not last <= item["effective_min"] <= item["known_min"] or item["known_min"] < row["first_min"]:
            issues.append("CHECK_REVISION_TIME")
        kind, last = item["kind"], item["effective_min"]
        active = kind == "replace"
        if active != (item["value_minor"] is not None):
            issues.append("CHECK_REPLACEMENT")
        value = item["value_minor"] or 0
    return value, active, kind


def evaluate(t, p, cut):
    events = index(t["orders"])
    history = group(t["changes"], "conversion", events)
    output = []
    for key, r in events.items():
        require(r["freeze_min"] <= p["cut_min"], "REVERSED_CUTS")
        issues = [] if r["occurred_min"] <= r["first_min"] else ["CHECK_ORIGINAL"]
        old, counted, _ = at(r, history[key], r["freeze_min"], issues)
        new, active, kind = at(r, history[key], p["cut_min"], issues)
        fact = dict(frozen_minor=old, current_minor=new, delta_minor=new-old,
                    active=int(active), count_change=int(active)-int(counted), kind=kind)
        output.append(finding(key, issues, **({k: None for k in fact} if issues else fact)))
    def total(k):
        return None if any(x["issues"] for x in output) else sum(x["values"][k] for x in output)
    return output, dict(net_change_minor=total("delta_minor"), active=total("active"),
                        count_change=total("count_change"), current_minor=total("current_minor"))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
