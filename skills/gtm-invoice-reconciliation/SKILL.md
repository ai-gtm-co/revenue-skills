---
name: gtm-invoice-reconciliation
description: "Compare a contract billing schedule with posted invoice lines and credit notes, preserving due dates, account IDs and individual schedule gaps."
---

# Billing schedule reconciliation

Did each billable schedule line produce the amount expected at this cut?

Use the subscription schedule as the comparison grain. Include only posted lines through the cut. Confirm the same tax and currency basis for schedules and postings. A credit needs a matching invoice on the same schedule and account.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Separate overdue unbilled amounts, excess billing and early postings. Show the signed residual and the gross exception amount. A balanced net can conceal offsetting errors.

Reconcile each held schedule line against its invoice and credit references. The owner is billing operations. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Which invoice lines hide behind a zero net variance?

Check each posted line against its scheduled date and source reference. Review credits separately. Never offset an overcharge on one customer against another customer's shortage.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-collections-aging`.
