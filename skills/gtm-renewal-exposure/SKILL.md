---
name: gtm-renewal-exposure
description: "Reconcile a renewal forecast to the expiring base one contract at a time. Use to distinguish open exposure, known churn and realized contraction from expansion or an unsupported renewal amount."
---

# Renewal forecast reconciliation

Freeze the contract population and match each forecast record to its actual renewal date and expiring amount. Keep an open amount unknown. Carry confirmed churn as explicit zero and cap each realized renewal at its own starting value for gross retention.

Reconcile the denominator before publishing a range. Show signed and absolute differences together, even if the net difference vanishes. Use the upper bound as a no-discount sensitivity case.

## How much of the expiring base remains exposed to a decision?

Reconcile the contract date, expiring balance and terminal outcome with the forecast owner. An open renewal provides a range and cannot be counted as a signed booking.

## Try the decision

Read the [contract and worked example](references/input.md). From this folder with Python 3.11 or later, run the original case and compare it with a changed edition.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

For an approved local export, pass the JSON path in place of `--demo`. To compare two files use `scripts/compare.py --before first.json --after second.json`. Match the same population and review any change of cutoff or parameters. The [decision card](references/decision.json) lists the measures. Use `--aggregate` to omit individual rows.

Report the decision to forecast lead with the supporting IDs, the reason for each exception and the next evidence to obtain. Withhold conclusions on an unverified population. REVIEW still requires human judgment. For the adjacent decision see `gtm-concession-policy`.
