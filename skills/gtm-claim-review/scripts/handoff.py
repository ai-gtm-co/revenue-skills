"""Summarize the local review for content owner."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from handoff_runtime import review, require


def decide(r):
    checks = r["checks"]
    held = [line for line in checks if line["reasons"]]
    return bool(held) or r["state"] == "HOLD", dict(lines=len(checks), held_lines=len(held),
        total_findings=sum(len(x["reasons"]) for x in held), unaffected_lines=len(checks)-len(held))


if __name__ == "__main__":
    raise SystemExit(review(__file__, 'gtm-claim-review', 'Content owner',
                            'Replace the affected line with current approved wording and recheck every dependent draft.', decide))
