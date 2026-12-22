---
name: gtm-collections-aging
description: "Reconcile invoice balances to cash allocations and age the outstanding amounts. Use to distinguish undisputed overdue invoices, disputed balances and unapplied cash."
---

# Receivables and unapplied cash

Which balances can the receivables owner responsibly review?

Reconcile each cash receipt before looking at aging. Require a valid invoice and customer on both sides of every allocation. Preserve unallocated cash separately. An invoice due today belongs to the current bucket.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Report current, 1–30, 31–60, 61–90 and older balances plus the disputed subset and unapplied receipts. Keep follow-up suggestions internal. Do not infer permission to contact a customer or write off a debt.

Review disputed amounts and unapplied receipts with the cash application owner. The owner is receivables operations. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Could a payment in suspense be obscuring an overdue receivable?

Ask cash operations for allocation references and dispute status. Age only outstanding balances as of the cut. Unapplied cash cannot settle a guessed invoice.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-renewal-triage`.
