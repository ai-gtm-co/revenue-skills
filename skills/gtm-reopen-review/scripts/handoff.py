"""Summarize the local review for commercial planning."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from handoff_runtime import review, require


def decide(r):
    gain = r["gain"]
    require(gain["denominator"] > 0)
    return bool(r["displaced"] or gain["numerator"] <= 0 or r["lockedGainIfZero"] < 0), dict(
        unit=r["unit"], gain=gain, downside_at_zero=r["lockedGainIfZero"], currency=r["currency"],
        displaced=len(r["displaced"]), excluded=len(r["excluded"]),
        locked_break_even=r["breakEvenLocked"], free_units=r["freeUnits"])


if __name__ == "__main__":
    raise SystemExit(review(__file__, 'gtm-reopen-review', 'Commercial planning',
                            'Confirm capacity and displacement with the owner before reconsidering a declined request.', decide))
