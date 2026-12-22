---
name: gtm-service-credits
description: "Reconcile modeled service credits to a recurring charge using the union of outage minutes, planned maintenance and a tiered service threshold. Hold a claim when an incident feed is incomplete."
---

# Service credit review

Confirm that the agreement actually uses fixed downtime minutes and the supplied tiers. Work from one agreed service interval and a verified charge for each subscription. Treat maintenance exclusions as reviewed facts. Keep partial feeds visible.

Combine overlapping incidents before removing maintenance time. Show which threshold the remaining minutes reach. Compare the modeled credit with the statement, keeping claims, actual credits and cash separate.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Did duplicate incident reports push the account into the wrong credit tier?

Verify interval overlap, maintenance exclusions and the eligible service charge for each account. A modeled credit does not authorize a refund or a change to an invoice.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-payment-recovery`.
