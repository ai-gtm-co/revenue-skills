---
name: gtm-settlement-links
description: "Investigate a weekly settlement mismatch across operating lanes. Link each reversal to the original receipt, keep native currencies separate and reconcile reported net balances after late postings."
---

# Receipt and reversal reconciliation

Request independent balances by lane and currency. Trace each reversal to one positive receipt. Check posting time, original lane and cumulative reversed amount. Exclude later receipts from the current close.

Return a native balance for each lane only after those checks. Do not calculate a cross-currency net or assign an unlinked refund to a different receipt to make the total agree.

## Does every reversal belong to an earlier receipt in the same currency?

Obtain the original receipt, currency and reversal reference and tie the lane back to the signed closing balance. Do not post refunds, convert balances or offset mismatches across currencies.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by Revenue accounting. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-queue-bridge`.
