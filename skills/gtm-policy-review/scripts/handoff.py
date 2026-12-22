"""Summarize the local review for experiment owner."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from handoff_runtime import review, require


def decide(r):
    estimated = r["state"] == "ESTIMATE"
    interval = r["interval"] if estimated else None
    audit = r["audit"]
    return not estimated or interval[0] <= 0, dict(estimated=estimated, interval=interval,
        clusters=audit["clusters"], unsupported=audit["unsupported"], missing=audit["missing"], tiny_support=audit["tiny"])


if __name__ == "__main__":
    raise SystemExit(review(__file__, 'gtm-policy-review', 'Experiment owner',
                            'Review support, assignment integrity and the downside bound before changing policy.', decide))
