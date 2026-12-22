---
name: gtm-owner-acceptance
description: "Resolve disputed lead ownership from dated assignment offers and acceptance receipts. Use during territory changes or delayed acknowledgements where the latest proposed owner may be wrong."
---

# Owner acceptance history

Start with a verified owner at the beginning of the window. Replay accepted transfers visible at the cut in acceptance order. Check that each transfer starts from the then-current owner. An offer with no visible acceptance leaves the previous owner in place.

Keep ties and broken chains for a human to reconcile. Report how many offers are outstanding alongside the effective assignments.

## Which owner had actually accepted responsibility at the cut?

Ask routing operations for a dated acceptance receipt and reconcile the chain from the prior owner. Leave live ownership and pending offers untouched.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by Revenue routing. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-deadline-queue`.
