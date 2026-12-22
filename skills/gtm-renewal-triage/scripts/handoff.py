"""Summarize the local review for customer success operations."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from handoff_runtime import review, require


def decide(r):
    exposure = r["exposureByQueue"]
    control = sum(exposure.get(k, 0) for k in ("denominator", "service", "instrumentation"))
    require(sum(a["value"] for a in r["accounts"]) == sum(exposure.values()))
    restricted = sum(a["contact"] == "hold" for a in r["accounts"])
    return bool(restricted or any(a["queue"] != "routine" for a in r["accounts"])), dict(
        unit=r["unit"], contact_holds=restricted,
        currency=r["currency"], service_and_measurement=control, amounts=exposure,
        earliest_days_left=min((a["daysLeft"] for a in r["accounts"]), default=None))


if __name__ == "__main__":
    raise SystemExit(review(__file__, 'gtm-renewal-triage', 'Customer success operations',
                            'Reconcile service incidents and seat definitions before assigning an adoption intervention.', decide))
