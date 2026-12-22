---
name: gtm-evidence-expiry
description: "Audit a commercial claim register before a proposal, launch or renewal. Bind proof to the current revision, count independent origins and surface conflicts, withdrawals and expired evidence."
---

# Commercial evidence expiry

Build a list of claim IDs and owners before assembling a brief. Keep the actual text in the controlled source. Require proof for the exact current revision and record the date the evidence became available.

Show the current independent support, nearest expiration and any counterevidence. Trace repeated summaries to one original source. If that origin withdraws a statement, never revive an older copy. Hold a disputed claim even with sufficient positive evidence. Ask the named owner for a dated replacement or remove the claim from the draft.

Use current proof as a prerequisite for separate editorial and distribution review. This tool cannot certify truth, independence or permission to publish.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Does a new supporting note actually supersede the disputed proof?

Confirm its original source, publication scope, observed time and exact revision before replacing the claim. A repeated quotation cannot establish an independent second source.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-claim-review`.
