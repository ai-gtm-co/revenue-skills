"""Separate a source change from a parser change or failed read."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, days

OWNER = "research operations"
NEXT = "Recheck the same source and bind the observed content and rule to a new confirmation."


def evaluate(t, p, cut):
    output = []
    for r in t["reads"]:
        mode = r["result"]
        received = mode in ("full", "unchanged")
        issues = []
        if not r["prior"] <= r["checked"] <= cut:
            issues.append("OBSERVATION_TIME")
        if (r["current_body"] is not None) != received:
            issues.append("BODY_RECEIPT")
        if mode == "unchanged" and r["current_body"] != r["previous_body"]:
            issues.append("VALIDATOR_MISMATCH")
        if not received:
            issues.append("NO_CURRENT_READ" if mode == "timeout" else "MISSING_SOURCE")
        confirmed = r["checked"] if not issues else r["prior"] if r["prior"] <= cut else None
        age = days(confirmed, cut) if confirmed else None
        changed = r["previous_body"] != r["current_body"] if not issues else None
        current = not issues and age < p["valid_days"]
        action = ("RETRY" if issues else "REFRESH" if not current else "NEW_BODY" if changed else
                  "REPARSE" if r["old_rule"] != r["rule"] else "REUSE")
        output.append(finding(r["id"], issues, current=current, age_days=age, action=action,
                              changed=changed, parser_change=r["old_rule"] != r["rule"]))
    actions = [r["values"]["action"] for r in output]
    return output, dict(needs_check=actions.count("RETRY"), expired=actions.count("REFRESH"),
                        new_body=actions.count("NEW_BODY"), reparse=actions.count("REPARSE"),
                        reusable=actions.count("REUSE"))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
