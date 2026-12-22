---
name: gtm-advocate-load
description: "Review reference fatigue across sales and marketing using a rolling contact limit, outstanding invitations, temporary pauses and explicit customer opt-outs."
---

# Advocate contact capacity

Count recent requests across every team. A contact exactly one window ago falls outside the count. An unanswered invitation blocks another request even if it predates the window. Respect customer-specific limits, opt-outs and pauses before looking at headroom.

Use the tighter of the organization and customer caps. Treat the result as a check today. Recheck future capacity when an actual invitation is considered.

## Who has room for another request without violating the contact policy?

Reconcile the complete cross-team request register with customer success before offering a match. Keep open invitations, opt-outs and pause dates intact in every scenario.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by customer success. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-reference-rights`.
