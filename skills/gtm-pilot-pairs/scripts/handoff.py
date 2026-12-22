"""Summarize the local review for pilot design."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from handoff_runtime import review, require


def decide(r):
    require(r["assigned"] is False and r["paired"] == len(r["pairs"]) * 2)
    require(r["eligible"] == r["paired"] + len(r["unmatched"]))
    return bool(r["unmatched"]), dict(pairs=len(r["pairs"]), eligible=r["eligible"],
        excluded=len(r["excluded"]), unmatched=len(r["unmatched"]), maximum_gap=max(
            (pair["gap"] for pair in r["pairs"]), default=None))


if __name__ == "__main__":
    raise SystemExit(review(__file__, 'gtm-pilot-pairs', 'Pilot design',
                            'Check common ownership and exclusions before freezing the design for independent assignment.', decide))
