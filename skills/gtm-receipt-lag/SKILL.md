---
name: gtm-receipt-lag
description: "Investigate an inbound lead reported after an SLA cutoff. Separate original form time, first accepted receipt and later redeliveries before judging a rep or changing a route."
---

# Inbound receipt lag

Get a request register and an independent delivery ledger. Use the first accepted receipt visible by the decision minute. A retry must never reset the clock. Watch for ignored deliveries that precede a valid receipt.

Return capture delay, hidden records and slow intake separately. A lead outside the visible population cannot be used to judge the response team.

## Did the routing team know about the request in time?

Compare the original form timestamp with the first accepted delivery and confirm both against the intake log. A receipt establishes visibility only. It carries no permission to contact anyone.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by Marketing operations. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-business-clock`.
