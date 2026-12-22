"""Summarize the local review for account planning."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from handoff_runtime import review, require


def decide(r):
    gap = r["required"] - r["covered"]
    require(gap >= 0)
    witnesses = r["obstructions"]
    return bool(gap or r["critical"]), dict(missing_roles=gap, covered=r["covered"], required=r["required"],
                           critical_people=len(r["critical"]), smallest_obstruction=min(
                               (len(x["roles"]) for x in witnesses), default=0))


if __name__ == "__main__":
    raise SystemExit(review(__file__, 'gtm-buying-group', 'Account planning',
                            'Check whether the uncovered role has its own current approver and evidence.', decide))
