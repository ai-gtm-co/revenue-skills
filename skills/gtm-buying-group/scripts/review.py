"""Check documented responsibilities without identifying a person."""
from pathlib import Path as _SkillPath
import sys as _local_sys
_local_sys.path.insert(0, str(_SkillPath(__file__).resolve().parent))
from skillio import command, fields, integer, need, rows, token, unique


def review(x):
    fields(x,"schema allowed questions now site parent required mandates")
    need(x["schema"] == "site-roles/1" and type(x["allowed"]) is type(x["questions"]) is bool, "Contract")
    if not x["allowed"]:
        return dict(schema="coverage-review/1",state="HOLD",reason="SCOPE",evidence=[],
                    handoff="Ask the site owner to verify access.")
    site, parent, now = token(x["site"]), token(x["parent"]), integer(x["now"])
    required = unique(token(s) for s in rows(x["required"],32))
    active = {}
    scoped = set()
    for r in rows(x["mandates"],500,0):
        fields(r,"site parent role start until evidence verified")
        if (token(r["parent"]),token(r["site"])) != (parent,site):
            continue
        k = token(r["role"])
        need(k not in scoped and type(r["verified"]) is bool and
             integer(r["start"]) < integer(r["until"]),"Resolve role revisions first")
        scoped.add(k)
        ref = token(r["evidence"])
        if k in required and r["verified"] and r["start"] <= now < r["until"]:
            active[k] = ref
    gaps = sorted(set(required)-active.keys())
    question = ({"site":site,"role":gaps[0],"ask":"Which current site record establishes this mandate?"}
                if gaps and x["questions"] else None)
    return dict(schema="coverage-review/1",state="HOLD" if gaps else "REVIEW",
                reason="MISSING_ROLE" if gaps else "DOCUMENTED",site=site,missing=gaps,question=question,
                evidence=sorted(set(active.values())),
                handoff="Ask the site steward for current mandates." if gaps and question else
                        "Keep the gap on hold." if gaps else "Check separate-person rules before sign-off.")


if __name__ == "__main__":
    raise SystemExit(command(review,"review.json"))
