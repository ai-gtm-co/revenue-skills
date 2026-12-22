"""Check independence before consuming outcomes. One parent per proposed branch."""
from pathlib import Path as _SkillPath
import sys as _local_sys
_local_sys.path.insert(0, str(_SkillPath(__file__).resolve().parent))
from collections import defaultdict

from skillio import command, fields, need, rows, token, unique


def review(x):
    fields(x,"schema allowed frozen pairs branches")
    need(x["schema"] == "pair-register/1" and type(x["allowed"]) is type(x["frozen"]) is bool,"Contract")
    def hold(reason):
        return dict(schema="pair-check/1",state="HOLD",reason=reason,evidence=[],
                    handoff="Confirm permitted parent mapping and freeze the assignment unit first.")
    if not x["allowed"]:
        return hold("SCOPE")
    if not x["frozen"]:
        return hold("NOT_FROZEN")
    owner = {}
    for b in rows(x["branches"],10000):
        fields(b,"id parent")
        k = token(b["id"])
        need(k not in owner,"Duplicate branch")
        owner[k] = token(b["parent"]) if b["parent"] is not None else None
    groups = defaultdict(list)
    used, ids = [], []
    missing = False
    for p in rows(x["pairs"],5000):
        fields(p,"id left right")
        ids.append(token(p["id"]))
        for side in ("left","right"):
            k = token(p[side])
            used.append(k)
            if owner.get(k) is None:
                missing = True
            else:
                groups[owner[k]].append(dict(branch=k,pair=p["id"]))
    unique(ids)
    unique(used)
    if missing:
        return hold("MISSING_PARENT")
    conflicts = [{"parent":k,"units":sorted(v,key=lambda r:r["branch"])}
                 for k,v in sorted(groups.items()) if len(v)>1]
    return dict(schema="pair-check/1",state="HOLD" if conflicts else "REVIEW",
                reason="SHARED_PARENT" if conflicts else "DISTINCT_PARENTS",
                collisions=conflicts,evidence=sorted(ids),lift=None,
                handoff="Regroup shared branches by parent before assignment. Withdraw exposed contrasts."
                if conflicts else "Check shared staff and territory spillovers before randomization.")


if __name__ == "__main__":
    raise SystemExit(command(review,"review.json"))
