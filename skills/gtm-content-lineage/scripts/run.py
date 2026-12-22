"""Trace an outdated product claim through its live and draft descendants."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require, index, group

OWNER = "content operations"
NEXT = "Give live placements and their first outdated ancestor to each channel owner for inspection."


def evaluate(t, p, cut):
    roots, assets = index(t["roots"]), index(t["uses"])
    require(group(t["uses"], "claim", roots).keys() == roots.keys(), "MISSING_DERIVATIVE")
    output = []
    for r in t["uses"]:
        cursor, seen, path = r, set(), []
        while cursor is not None:
            require(cursor["id"] not in seen, "CYCLE")
            seen.add(cursor["id"])
            require(cursor["claim"] == r["claim"], "WRONG_ROOT")
            path.append(cursor)
            parent = cursor["parent"]
            require(parent is None or parent in assets, "MISSING_PARENT")
            cursor = assets.get(parent)
        revision = roots[r["claim"]]["revision"]
        stale = [a["id"] for a in reversed(path) if a["revision"] != revision]
        issues = []
        if r["id"] in stale:
            issues.append("STALE_COPY")
        if any(key != r["id"] for key in stale):
            issues.append("STALE_PARENT")
        output.append(finding(r["id"], issues, depth=len(path), live=r["live"], root=path[-1]["id"],
                              first_stale=stale[0] if stale else None, current=not stale))
    affected = [r for r in output if r["issues"]]
    return output, dict(live_affected=sum(r["values"]["live"] for r in affected),
                        affected=len(affected), inherited=sum("STALE_PARENT" in r["issues"] for r in affected),
                        assets=len(output))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
