---
name: gtm-territory-capacity
description: "Model sales territory capacity from available minutes, ramp, protected work and account service expectations. Use before hiring or reallocating territories."
---

# Territory workload and ramp

Where does service demand exceed the minutes the team actually has?

Choose one planning period and one accountable territory per seat. Start from scheduled minutes after leave. Apply ramp before subtracting protected obligations. Preserve account service weights and keep spare capacity in other territories separate.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Report demand, usable minutes, local gaps and excess committed time. Rerun with the proposed ramp assumptions and compare the shortages. Only the planning owner can decide on staffing or reassignment.

Review account service requirements and protected commitments with the territory owner. The owner is revenue planning. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Can the overloaded territory use spare time elsewhere without breaking a promise?

Ask for authorized cross-coverage, actual ramp and reserved minutes. Recalculate by local territory. Aggregate headcount cannot offset shortages across an ineligible boundary.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-routing-simulation`.
