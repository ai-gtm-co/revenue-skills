"""Explain entries, exits and stale memberships at a campaign cutoff."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import days, finding, main, require

OWNER = "marketing operations"
NEXT = "Rebuild the exclusions and compare each known membership against its destination record."


def evaluate(t, p, cut):
    rows = []
    moves = []
    drift = stale = 0
    for r in t["members"]:
        require(all(not r[k] or r[k] <= cut for k in ("last_active", "previous_exit")), "FUTURE_TRAIT")
        if r["blocked"]:
            state, reason = False, "BLOCK"
        elif r["tier"] != "pro":
            state, reason = False, "PLAN"
        elif not r["previous"] and r["previous_exit"] and days(r["previous_exit"], cut) < p["reentry_days"]:
            state, reason = False, "COOLDOWN"
        elif r["fit"] is None or not r["last_active"]:
            state, reason = None, "MISSING_TRAIT"
        elif days(r["last_active"], cut) >= p["active_days"]:
            state, reason = False, "INACTIVE"
        else:
            state = r["fit"] >= p["min_fit"]
            reason = "FIT" if state else "BELOW_FIT"
        move = ("UNKNOWN" if state is None else ("STAY" if r["previous"] else "ENTER") if state
                else ("EXIT" if r["previous"] else "OUT"))
        moves.append(move)
        issues = []
        if state is None:
            issues.append("MISSING_TRAIT")
        elif r["synced"] != state:
            issues.append("MISSING_MEMBER" if state else "STALE_MEMBER")
            drift += 1
            stale += int(not state)
        rows.append(finding(r["id"], issues, move=move, reason=reason, expected=state, synced=r["synced"]))
    return rows, dict(drift=drift, stale=stale, entries=moves.count("ENTER"), exits=moves.count("EXIT"),
                      retained=moves.count("STAY"), unknown=moves.count("UNKNOWN"),
                      eligible=moves.count("STAY")+moves.count("ENTER"))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
