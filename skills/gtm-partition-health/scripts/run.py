"""Detect missing slices and unusual volumes by weekday."""
from statistics import median
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import days, finding, group, index, main, require

OWNER = "data operations"
NEXT = "Reconcile each source partition and check the weekday history before scheduling any reload."


def evaluate(t, p, cut):
    parts = index(t["cuts"])
    history = group(t["history"], "slice", parts)
    index(t["cuts"], "day")
    rows = []
    gross = net = duplicates = unusual = 0
    for key, part in parts.items():
        day = part["day"]
        require(day <= cut, "OPEN_DATE")
        index(history[key], "day")
        reference = [r["total"] for r in history[key] if r["verified"] and r["day"] < day
                     and days(r["day"], day) % 7 == 0]
        duplicate = part["loaded"]-part["null_keys"]-part["unique_valid"]
        require(duplicate >= 0, "KEY_TOTALS")
        gap = part["loaded"]-part["expected"]
        issues = []
        if gap:
            issues.append("VOLUME_GAP")
        if duplicate:
            issues.append("DUPLICATES")
        if part["null_keys"]:
            issues.append("NULL_KEY")
        center = threshold = None
        if len(reference) < p["min_weeks"]:
            issues.append("SHORT_HISTORY")
        else:
            # Use twice the median so even-sized integer samples retain their half-row value.
            center = int(2*median(reference))
            mad2 = int(median([abs(2*x-center) for x in reference]))
            threshold = max(2*p["min_rows"], p["deviations"]*mad2)
            if abs(2*part["loaded"]-center) > threshold:
                issues.append("VOLUME_SHIFT")
                unusual += 1
        gross += abs(gap)
        net += gap
        duplicates += duplicate
        rows.append(finding(key, issues, prior_weeks=len(reference), median_twice=center,
                            allowance_twice=threshold, gap=gap, duplicates=duplicate))
    return rows, dict(gross_rows=gross, net_rows=net, anomalies=unusual, duplicate_rows=duplicates)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
