---
name: gtm-staffing-queue
description: "Simulate an SLA queue with staggered arrivals, priority, staffed breaks and work that must finish in one shift. Use for coverage planning when total headcount or available minutes hide late and unplaced jobs."
---

# Shift coverage simulator

Choose a common minute origin. Split shifts at breaks, reservations and lane changes. Use net productive windows and a separate duration estimate for each arrival.

Walk the job order. Distinguish late placement from no contiguous block. Try moving a break or changing a specialist window before increasing headcount. Check what moved for the other jobs.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Which deadline fails despite apparent spare capacity?

Check the lane, net shift boundaries and uninterrupted handling time for each failed placement. A simulated assignment cannot reserve a person or alter a queue.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-territory-capacity`.
