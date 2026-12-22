"""Recheck purpose, scope and withdrawal on both clocks."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, index, require, main

OWNER = "data stewardship"
NEXT = "Confirm the exact subject, purpose, channel and grant evidence for both moments."


def evaluate(t, p, cut):
    grants = index(t["grants"])
    require(grants.keys() == index(t["checks"]).keys(), "GRANT_MAP")
    out = []
    for q in t["checks"]:
        g = grants[q["id"]]
        require(q["start_min"] < q["due_min"] and g["from_min"] < g["until_min"], "TIME_ORDER")
        errors = []
        if not g["verified"] or g["status"] == "unknown":
            errors.append("UNVERIFIED_GRANT")
        if any(g[k] != q[k] for k in ("subject", "purpose", "channel")):
            errors.append("PURPOSE_SCOPE")

        def right(at):
            return (not errors and g["status"] == "allow" and g["from_min"] <= at < g["until_min"]
                    and (g["withdrawn_min"] is None or at < g["withdrawn_min"]))

        start = right(q["start_min"])
        reply = start and right(q["due_min"])
        code = ("CHECK_PROOF" if errors else "DO_NOT_ASK" if not start else
                "REPLY_CLOSED" if not reply else "SCENARIO_ONLY")
        out.append(finding(q["id"], errors, at_use=start, at_reply=reply, disposition=code))
    return out, dict(blocked_at_use=sum(not r["values"]["at_use"] for r in out),
                     lost_at_reply=sum(r["values"]["at_use"] and not r["values"]["at_reply"] for r in out),
                     unresolved=sum(bool(r["issues"]) for r in out))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
