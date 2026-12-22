"""Derive a restart point for one ordered outbox from local evidence only."""
from collections import defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, group, index, main, require

OWNER = "integration owner"
NEXT = "Resolve the first blocked offset. Require evidence of absence before retrying a timed-out request."


def replay(events, p):
    attempts = 0
    state, due = "READY", 0
    for event in sorted(events, key=lambda x: (x["at"], x["id"])):
        when, result = event["at"], event["result"]
        if when > p["now"]:
            continue
        if state == "LOOKUP":
            if result == "observed":
                state, due = "DONE", None
            elif result == "absent":
                state = "DEAD_LETTER" if attempts >= p["limit"] else "RETRY"
                due = None if state == "DEAD_LETTER" else when + p["delay"] * 2**(attempts-1)
            else:
                return "UNSAFE_RETRY", None, attempts
        elif state not in ("READY", "RETRY") or result in ("absent", "observed"):
            return "CONTRADICTION", None, attempts
        elif when < due:
            return "EARLY_RETRY", None, attempts
        else:
            attempts += 1
            if result == "accepted":
                state, due = "DONE", None
            elif result == "timeout":
                state, due = "LOOKUP", None
            elif result == "rejected" or attempts >= p["limit"]:
                state, due = "DEAD_LETTER", None
            else:
                state, due = "RETRY", when + max(event["retry_after"], p["delay"] * 2**(attempts-1))
    if state == "RETRY" and due > p["now"]:
        state = "WAIT"
    return state, due, attempts


def evaluate(t, p, cut):
    records = sorted(t["outbox"], key=lambda x: x["offset"])
    index(records, "offset")
    require(all(r["offset"] > p["checkpoint"] for r in records), "OFFSET_SCOPE")
    signatures = defaultdict(set)
    for row in records:
        signatures[row["key"]].add(tuple(row[f] for f in ("entity", "version", "operation", "body")))
    replies = group(t["evidence"], "key", signatures)
    require(len({(r["key"], r["at"]) for r in t["evidence"]}) == len(t["evidence"]), "AMBIGUOUS_CLOCK")
    processed, versions = set(), index(t["prior"])
    point, barrier, result = p["checkpoint"], None, []
    deduplicated = confirmed = total_attempts = 0
    for row in records:
        key, offset, target = row["key"], row["offset"], row["entity"]
        latest = versions.get(target)
        due, attempts = None, 0
        if barrier is not None:
            state = "BLOCKED"
        elif offset != point + 1:
            state = "GAP"
        elif len(signatures[key]) != 1:
            state = "KEY_CONFLICT"
        elif key in processed:
            state = "DUPLICATE"
            deduplicated += 1
        elif latest and latest["operation"] == "delete" and row["operation"] != "delete":
            state = "RESURRECTION"
        elif row["version"] != (latest["version"] if latest else 0) + 1:
            state = "REVISION_GAP"
        else:
            state, due, attempts = replay(replies[key], p)
            total_attempts += attempts
        if state == "DONE":
            processed.add(key)
            versions[target] = row
            confirmed += 1
        issues = []
        if state in ("DONE", "DUPLICATE"):
            point = offset
        else:
            issues.append(state)
            barrier = point + 1
        result.append(finding(row["id"], issues, offset=offset, state=state, delivery_key=key,
                              attempts=attempts, earliest=due, blocked_at=barrier))
    return result, dict(safe_through=point, blocked_at=barrier, confirmed=confirmed,
                        duplicate_offsets=deduplicated, attempts_observed=total_attempts)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
