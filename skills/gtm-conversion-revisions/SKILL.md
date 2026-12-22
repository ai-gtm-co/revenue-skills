---
name: gtm-conversion-revisions
description: "Reconcile partial refunds, canceled orders or corrected conversion values. Rebuild frozen and current amounts from ordered restatements and terminal retractions without adding a replacement twice."
---

# Conversion revision ledger

Keep the original publication and its freeze time. For each late revision give the order, event, version, effective minute and known minute. Withhold the revised total until the sequence is complete.

With the full repository, run `python -I -B -S workflows/operate.py conversion-revisions --demo --memo` at its root. Keep the complete local JSON with `--out` at a fresh private path. The standalone workflow below uses just this unit.

Use a dated original and a separately registered, versioned adjustment history. A restatement gives the full new amount. A retraction removes the conversion. Validate the visible sequence at each cut, including the freeze.

Show the original, then-known, current and signed difference. A zero restatement retains the conversion count. A retraction removes it. Do not infer either event from a missing row.

## How much value changed after the report closed?

Get the missing receipt for each revision and reconcile both the active count and the signed value change. Do not submit adjustments, reopen periods or alter source receipts.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by Marketing analytics. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-report-reopening`.
