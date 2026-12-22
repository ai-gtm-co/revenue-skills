---
name: gtm-booking-handoff
description: "Check the handoff from closed-won CRM records to signed orders and implementation owners. Use before booking review, provisioning or kickoff."
---

# Signed order handoff

Which closed-won opportunities can proceed to an internal handoff review?

Match on the opportunity key and signed revision. Check the customer key, line-level totals and first service date against the reviewed booking basis. Separate implementation assignment from sales ownership. Retain a gap on one order even when another order offsets it.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Show each held deal once, its gap and the exact missing evidence. Hand off only the eligible review subset. Avoid treating the output as a booking, provisioning request or revenue recognition decision.

Compare the source order revision, customer ID and owner assignment with the signed record. The owner is the order operations lead. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Does an order still match after two line errors cancel at deal level?

Reconcile signed line IDs, quantities, owner and agreement revision before passing the record to billing. A matched deal total never resolves an unsigned line or an incorrect destination.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-invoice-reconciliation`.
