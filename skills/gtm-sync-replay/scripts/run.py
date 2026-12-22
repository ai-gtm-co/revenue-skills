"""CRM sync replay. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, group, require


def evaluate(t, p, cut):
    state = {r["id"]: (r["version"], r["deleted"]) for r in t["snapshot"]}
    cursor = p["cursor"]
    by_seq = group(t["events"], "seq")
    require(cursor <= p["end_seq"] and all(cursor < s <= p["end_seq"] for s in by_seq), "WINDOW")
    duplicate, error = 0, None
    for seq in sorted(by_seq):
        batch = by_seq[seq]
        fields = {(r["entity"], r["version"], r["op"], r["fingerprint"]) for r in batch}
        if seq != cursor + 1:
            error = "SEQUENCE_GAP"
        elif len(fields) != 1:
            error = "DIVERGENT_RETRY"
        else:
            entity, version, op, _ = fields.pop()
            old, deleted = state.get(entity, (0, False))
            if version != old + 1:
                error = "ENTITY_VERSION"
            elif deleted != (op == "restore") or (op == "delete" and not old):
                error = "TOMBSTONE"
            else:
                state[entity] = (version, op == "delete")
                duplicate += len(batch) - 1
                cursor = seq
        if error:
            break
    if not error and cursor != p["end_seq"]:
        error = "SEQUENCE_GAP"
    deleted = sum(flag for _, flag in state.values())
    row = finding("partition", [error] if error else [], first_blocked=cursor+1 if error else None)
    return [row], dict(safe_through=cursor, duplicate_deliveries=duplicate, live=len(state)-deleted, deleted=deleted)


OWNER = 'integration engineering'
NEXT = 'Recover the earliest missing or conflicting source position and replay from the original checkpoint.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
