---
name: gtm-shipment-grain
description: "Rebuild fulfillment counts when one job ships in parts or one dispatch covers multiple obligations. Use to explain the difference between packages sent, jobs touched, completed jobs and remaining units."
---

# Shipments and service obligations

Require a roster of obligations and a dispatch allocation ledger. Count unique shipment IDs and group accepted quantities by obligation within the same operating hub. Never treat the number of ledger lines as the number of jobs.

Show partial fulfillment, untouched demand and overdelivery separately. A missing allocation cannot be inferred from a payment or a closed status.

## How many distinct promises did those shipments actually complete?

Reconcile the manifest with promised units and check the split and shared dispatch allocations at the affected hub. Never close a job, release stock or infer settlement from a dispatch.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by Fulfillment operations. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-settlement-links`.
