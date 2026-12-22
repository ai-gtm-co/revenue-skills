"""Summarize the local review for routing operations."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from handoff_runtime import review, require


def decide(r):
    before, after = r["firstFit"], r["proposed"]
    blocked = r["withheld"]
    require(not (set(after["assignment"]) & set(blocked)))
    moved = sum(k in before["assignment"] and before["assignment"][k] != v for k,v in after["assignment"].items())
    newly_covered = len(set(after["assignment"]) - set(before["assignment"]))
    lost = len(set(before["assignment"]) - set(after["assignment"]))
    require(newly_covered - lost == after["count"] - before["count"])
    return bool(blocked or moved or lost), dict(newly_covered=newly_covered, lost=lost, moved=moved,
                                       withheld=len(blocked), no_slot=sum(v=="no-free-slot" for v in blocked.values()))


if __name__ == "__main__":
    raise SystemExit(review(__file__, 'gtm-route-audit', 'Routing operations',
                            'Confirm current eligibility, owner locks and free capacity before considering a move.', decide))
