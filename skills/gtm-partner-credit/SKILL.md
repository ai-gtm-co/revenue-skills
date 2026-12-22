---
name: gtm-partner-credit
description: "Check partner registrations and revenue splits against the eligible window for each closed opportunity. Use when multiple partners claim the same deal."
---

# Partner registration and credit

Can each partner allocation be traced to one valid registration and one closed deal?

Confirm the deal-level partner pool and the effective closing date. Check registration status on that date. Never count sourced and assisted claims as separate copies of the same revenue. Keep the entire pool on hold if its split cannot close.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Give the eligible pool, held amount, residual and partner-level credits on undisputed deals. Describe the registration limitation. A credit allocation is an internal model and cannot settle a partner payout.

Resolve the conflicting registration or split with the channel owner before assigning credit. The owner is channel operations. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Do registrations and split claims refer to the same opportunity revision?

Trace the largest disputed pool to its eligible partners and check exact minor-unit conservation. Hold overlapping claims together and keep commission eligibility separate.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-compensation-check`.
