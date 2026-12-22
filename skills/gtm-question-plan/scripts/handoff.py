"""Summarize the local review for decision owner."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from handoff_runtime import review, require


def decide(r):
    check = r["check"]
    require(check["valid"] is True)
    base = (r["withoutQuestion"] or {}).get("floor")
    delta = r["floor"] - base if base is not None else None
    return delta is None or delta <= 0, dict(guaranteed_delta=delta, floor=r["floor"],
                                             fallback=base, branches=len(check["outcomes"]))


if __name__ == "__main__":
    raise SystemExit(review(__file__, 'gtm-question-plan', 'Decision owner',
                            'Verify the recipient, disclosure scope and fallback before drafting a question.', decide))
