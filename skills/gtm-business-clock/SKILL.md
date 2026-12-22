---
name: gtm-business-clock
description: "Reconstruct an SLA deadline from a form timestamp and approved staffed calendar. Use for split shifts, holidays and after-hours leads where wall time overstates the working time."
---

# Business-time service deadlines

Request the service calendar in UTC for each territory, with breaks removed and daylight changes already resolved. Count staffed minutes from submission, even before routing. Separate an exhausted promise from incomplete coverage of future shifts.

Give the routing lead both the wall-clock due minute and the usable time remaining. Do not extend a promise because the intake feed ran late.

## How many staffed minutes remain before each promise expires?

Verify the service calendar and ask the territory owner to supply any missing intervals through the deadline. Do not move a deadline to cover capture delay or missing calendar data.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by Revenue systems. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-owner-acceptance`.
