"""Opportunity stage evidence. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group, require, days


def evaluate(t, p, cut):
    rules = group(t["rules"], "stage")
    proofs = group(t["proof"], "deal", index(t["deals"]))
    rows, held, ready = [], 0, 0
    for deal in t["deals"]:
        entry, stage = deal["entered"], deal["stage"]
        require(entry <= cut and rules[stage], "STAGE_RULE")
        needed = set(index(rules[stage], "criterion"))
        for fact in proofs[deal["id"]]:
            require(fact["observed"] <= min(cut, fact["through"]), "EVIDENCE_DATE")
            if entry <= fact["observed"] and cut <= fact["through"]:
                needed.discard(fact["criterion"])
        issues = ["MISSING_PROOF"] if needed else []
        if days(entry, cut) > p["max_age_days"]:
            issues.append("STALE_STAGE")
        if not deal["next_step"] or deal["next_step"] < cut:
            issues.append("NEXT_STEP")
        if issues:
            held += deal["amount"]
        else:
            ready += deal["amount"]
        rows.append(finding(deal["id"], issues, stage=stage, age_days=days(entry, cut), missing=sorted(needed),
                            amount_minor=deal["amount"], next_step=deal["next_step"]))
    return rows, dict(held_minor=held, reviewable_minor=ready, open_minor=held+ready)


OWNER = 'sales operations'
NEXT = 'Ask the opportunity owner to substantiate the current stage and its next dated event.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
