---
name: gtm-usage-metering
description: "Audit usage-based billing from local event and charge exports. Deduplicate retries by producer and event, isolate conflicting payloads and reconcile measured units with two marginal pricing tiers."
---

# Usage metering reconciliation

Agree the producer namespace, billing window, unit and contract revision. Reconcile one customer and meter per line. Include zero-usage lines and repeat deliveries. Verify that a retry carries the same business content even if its arrival time differs.

Return the measured quantity, included units, marginal charge, quantity variance and amount variance by line. Quarantine both sides when one event key changes content. Show gross and net discrepancies together. Preserve the earlier billing cut when late events arrive.

Escalate exceptions to billing engineering. Never issue a debit, credit, refund or replacement invoice from this result.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Did a repeated event key represent a duplicate or a different producer?

Trace each logical event through the allowance and tier boundaries before examining the invoice. Withhold disputed usage whenever the same producer key carries two payloads.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-invoice-reconciliation`.
