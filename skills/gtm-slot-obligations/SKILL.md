---
name: gtm-slot-obligations
description: "Reconcile pending holds, confirmed bookings and release evidence before reusing meeting capacity. Use when a request timed out, a lease ended or a calendar shows space without a matching outcome."
---

# Booking obligation reconciliation

Take an inventory snapshot and the outcome of each attempt at one cutoff. Keep business request IDs separate from attempt IDs. Require a matching revision before trusting a terminal status.

Trace both the request and the slot. If either has a competing unresolved obligation, stop and reconcile the pair. Escalate a contradictory calendar without spending its apparent capacity.

## Can an apparently empty slot still be owed to someone?

Look up the original attempt and confirm its outcome against the matching revision. A timeout or an expired hold alone cannot release a slot.

## Try the decision

Read the [contract and worked example](references/input.md). From this folder with Python 3.11 or later, run the original case and compare it with a changed edition.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

For an approved local export, pass the JSON path in place of `--demo`. To compare two files use `scripts/compare.py --before first.json --after second.json`. Match the same population and review any change of cutoff or parameters. The [decision card](references/decision.json) lists the measures. Use `--aggregate` to omit individual rows.

Report the decision to scheduling lead with the supporting IDs, the reason for each exception and the next evidence to obtain. Withhold conclusions on an unverified population. REVIEW still requires human judgment. For the adjacent decision see `gtm-booking-handoff`.
