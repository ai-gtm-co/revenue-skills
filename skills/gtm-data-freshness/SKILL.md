---
name: gtm-data-freshness
description: "Audit warehouse job freshness with business watermarks, source counts, load times and downstream dependencies. Use when a green job may contain stale revenue data."
---

# Revenue data readiness

Did the successful load actually advance the business data?

Check source observation time separately from load completion. Compare independent source and destination counts at the same grain. Propagate exceptions along the dependency graph. A recent dashboard refresh cannot clear a stale upstream source.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Report the first broken sources and the affected downstream reports. Include age, row difference and the blocking dependencies. Keep any healthy branch independently reviewable. Do not rerun or change production schedules.

Recover the earliest failing source watermark and verify the dependent aggregates after a fresh load. The owner is data operations. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Which complete dashboard still depends on an incomplete upstream cut?

Trace the first stale business watermark across each dependent node. Reconcile expected partitions before refreshing. A recent job completion time cannot substitute for current source data.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-warehouse-grain`.
