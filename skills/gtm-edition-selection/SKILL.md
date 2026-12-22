---
name: gtm-edition-selection
description: "Check which playbook, product brief or policy revision was usable on an earlier date. Use for scheduled publications, late arrivals, supersession, expiry and withdrawal."
---

# Current playbook edition

Filter by when the register learned about an edition and when it took effect. Select the highest sequence satisfying both dates, then check its status. A missing confirmation leaves the request on hold.

A later withdrawal or expiration blocks the older edition. Do not fall back to the last approved text. Return a stable work and edition reference only for a current selection.

## Which revision was both known and effective at the time?

Check the edition sequence, effective window and receipt date with the content owner. Do not treat a newer file timestamp as proof of supersession.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by enablement operations. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-quote-anchor`.
