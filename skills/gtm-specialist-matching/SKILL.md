---
name: gtm-specialist-matching
description: "Assign indivisible specialist windows across conflicting demo requests using full enumeration. Use to inspect lost contribution, ties, prior review cost and the next best choice for each request in a small eligible queue."
---

# Specialist slot matching

Use only feasible routes priced for the same period. Remove occupied slots and committed requests first. Identify a previous approval by exact route and complete revision. An obsolete review may leave a route available for a new review.

Compare the full assignment with descending single-route value. For a displaced request, inspect the best result if its proposed route were compulsory. Separate an unattainable prior set from a free choice.

## What does the best single booking displace?

Confirm both the previous revision and current eligibility before preserving any proposed assignment. Leave confirmed bookings outside flexible value. A recommendation creates no calendar event.

## Try the decision

Read the [contract and worked example](references/input.md). From this folder with Python 3.11 or later, run the original case and compare it with a changed edition.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

For an approved local export, pass the JSON path in place of `--demo`. To compare two files use `scripts/compare.py --before first.json --after second.json`. Match the same population and review any change of cutoff or parameters. The [decision card](references/decision.json) lists the measures. Use `--aggregate` to omit individual rows.

Report the decision to presales manager with the supporting IDs, the reason for each exception and the next evidence to obtain. Withhold conclusions on an unverified population. REVIEW still requires human judgment. For the adjacent decision see `gtm-slot-obligations`.
