---
name: gtm-deal-desk
description: "Inspect multi-line quotes for discount, margin, validity and approval exceptions. Use for internal deal desk review of proposed commercial terms."
---

# Quote margin and approval review

Does the approval cover this exact price revision and every triggered exception?

Roll line amounts up before dividing. Preserve the approved revision, approver scope and expiry. A discount exception and a margin exception are separate checks. Do not use average line discounts to judge the total deal.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Report the net amount, weighted concession and gross margin by quote. Show uncovered exception types and expiry. Use the supplied controls only. This does not authorize a price or change the quote.

Verify the revised quote with the named approval owner and check the exception scope. The owner is the deal desk. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Would the approval still apply if a single line or currency changed?

Reprice one line and bind approval to the resulting revision, margin floor and discount. Never carry a prior exception to a materially changed offer.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-booking-handoff`.
