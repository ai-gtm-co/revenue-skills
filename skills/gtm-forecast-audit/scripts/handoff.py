"""Summarize the local review for forecast operations."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from handoff_runtime import review, require


def decide(r):
    total = r["all"]
    unresolved = len(r["unresolved"])
    require(total["n"] == total["resolved"] + unresolved)
    bounds = total["winRate"]
    return bool(unresolved), dict(unresolved=unresolved, resolved=total["resolved"], win_range=bounds,
                                  range_width=bounds[1]-bounds[0], brier_range=total["brier"])


if __name__ == "__main__":
    raise SystemExit(review(__file__, 'gtm-forecast-audit', 'Forecast operations',
                            'Verify the unresolved outcomes against the frozen horizon before crediting forecast accuracy.', decide))
