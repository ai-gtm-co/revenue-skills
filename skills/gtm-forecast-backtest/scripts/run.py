"""Pair each frozen forecast with a simple baseline for exactly the same horizon."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import bps, days, finding, main, require, rounded

OWNER = "forecast analytics"
NEXT = "Retrieve the original prediction and feature cut. Keep unreported outcomes out of both scorecards."


def evaluate(t, p, cut):
    result, seen = [], set()
    error = baseline = signed = volume = count = covered = wins = 0
    for row in t["windows"]:
        origin, end, recorded = row["origin"], row["end"], row["recorded"]
        identity = (row["series"], origin)
        require(identity not in seen and origin <= cut and days(origin, end) == p["horizon_days"], "WINDOW")
        seen.add(identity)
        require((row["actual_minor"] is None) == (recorded is None) and (not recorded or recorded >= end),
                "ACTUAL_CLOCK")
        estimate, lo, hi = row["estimate_minor"], row["low_minor"], row["high_minor"]
        require(lo <= estimate <= hi, "INTERVAL")
        issues = []
        if row["latest_input"] > origin:
            issues.append("LEAKAGE")
        if end > cut:
            issues.append("IMMATURE")
        elif not recorded or recorded > cut:
            issues.append("MISSING_ACTUAL")
        if issues:
            result.append(finding(row["id"], issues, scored=False))
            continue
        actual = row["actual_minor"]
        delta, naive = estimate - actual, abs(row["baseline_minor"] - actual)
        count += 1
        error += abs(delta)
        signed += delta
        volume += actual
        baseline += naive
        wins += abs(delta) < naive
        covered += lo <= actual <= hi
        result.append(finding(row["id"], [], scored=True, bias_minor=delta, baseline_error_minor=naive,
                              interval_hit=lo <= actual <= hi, saved_error_minor=naive - abs(delta)))
    if count < p["min_windows"]:
        for row in result:
            row["issues"].append("THIN_HISTORY")
    return result, dict(paired=count, better=wins, bias_minor=signed if count else None,
                        mean_absolute_minor=rounded(error, count) if count else None,
                        baseline_mean_absolute_minor=rounded(baseline, count) if count else None,
                        wape_bps=bps(error, volume), baseline_wape_bps=bps(baseline, volume),
                        skill_bps=bps(baseline-error, baseline), coverage_bps=bps(covered, count))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
