"""Funnel conversion by entry cohort. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group, bps, require, days, Counter, defaultdict


def evaluate(t, p, cut):
    require(p["horizon_days"] <= 3650, "HORIZON")
    histories = group(t["events"], "journey", index(t["journeys"]))
    rows, cohort, repeats, disputed = [], defaultdict(Counter), 0, 0
    for j in t["journeys"]:
        events = histories[j["id"]]
        require(all(e["on"] <= cut for e in events), "FUTURE_EVENT")
        starts = sorted(e["on"] for e in events if e["kind"] == "qualified")
        require(starts, "MISSING_ENTRY")
        start = starts[0]
        first = min((e["on"] for e in events if e["kind"] == "converted"), default=None)
        bad = bool(first and first < start)
        converted = bool(first and not bad and days(start, first) < p["horizon_days"])
        mature = days(start, cut) >= p["horizon_days"]
        group_stats = cohort[start[:7]]
        group_stats.update(entries=1, mature=int(mature), converted=int(converted and mature),
                           disputed=int(bad and mature))
        repeats += len(starts) - 1
        disputed += int(bad and mature)
        rows.append(finding(j["id"], ["STAGE_ORDER"] if bad else [], entry=start, mature=mature,
                            conversion=first, in_window=None if bad else converted))
    totals = Counter()
    for group_stats in cohort.values():
        totals.update(group_stats)
        group_stats["conversion_bps"] = (None if group_stats["disputed"] else
                                          bps(group_stats["converted"], group_stats["mature"]))
    return rows, dict(mature=totals["mature"], immature=len(rows)-totals["mature"], reentries=repeats,
                      conversion_bps=None if disputed else bps(totals["converted"], totals["mature"]),
                      monthly=dict(cohort))


OWNER = 'funnel analytics'
NEXT = 'Reconstruct disputed event order from source history and compare equal follow-up periods.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
