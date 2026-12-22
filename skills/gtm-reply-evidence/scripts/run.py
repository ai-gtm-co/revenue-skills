"""Bind a simulated reply to the right terms and question."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, index, require, main

OWNER = "proposal review"
NEXT = "Reconcile the correlation key, observation time and current terms revision."


def evaluate(t, p, cut):
    proposals = index(t["questions"])
    observed = index(t["outcomes"])
    require(observed.keys() == proposals.keys(), "REPLY_MAP")
    index(t["questions"], "token")
    index(t["outcomes"], "token")
    out = []
    for key, q in proposals.items():
        x = observed[key]
        positive = x["answer"] == "yes"
        silent = x["answer"] == "silence"
        issues = []
        if not x["checked"] or x["token"] != q["token"]:
            issues.append("UNVERIFIED_OUTCOME")
        if x["received_min"] != (None if silent else q["due_min"]):
            issues.append("DIFFERENT_CUT")
        if x["reviewed_revision"] != (q["revision"] if positive else None):
            issues.append("TERMS_MISMATCH")
        out.append(finding(key, issues, outcome=x["answer"] if not issues else None,
                           eligible_yes=positive and not issues))
    return out, dict(held_outcomes=sum(bool(r["issues"]) for r in out),
                     reviewed_yes=sum(r["values"]["eligible_yes"] for r in out),
                     silent=sum(r["values"]["outcome"] == "silence" for r in out))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
