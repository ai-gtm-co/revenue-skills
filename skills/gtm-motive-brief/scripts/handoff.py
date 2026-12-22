"""Summarize the local review for account research."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from handoff_runtime import review, require


def decide(r):
    statuses = [e["status"] for e in r["explanations"]]
    require(all(s in ("SUPPORTED", "CONTESTED", "CHALLENGED", "OPEN") for s in statuses))
    counts = {s: statuses.count(s) for s in sorted(set(statuses))}
    return not statuses or any(s != "SUPPORTED" for s in statuses), dict(
        explanation_counts=counts, known=r["known"], effective=r["effective"])


if __name__ == "__main__":
    raise SystemExit(review(__file__, 'gtm-motive-brief', 'Account research',
                            'Identify one authorized observation that could distinguish the conflicting explanations.', decide))
