---
name: gtm-reference-fit
description: "Build a customer reference shortlist for competing opportunities. Use when the best advocate appears on several deals and market, use case, customer conflicts or language constrain fit."
---

# Buyer and reference matching

Check channel, date, audience, market, use case, language and a documented conflict screen before using a score. Count distinct requests covered first. Among equal plans maximize total reviewed fit points, then choose the earliest sorted request and advocate pairs.

Give sales the opportunity-level result and uncovered requests. The fit review alone cannot settle permission, outcome evidence or availability. Recompute the full assignment after applying those constraints.

## Which assignment covers the most requests with distinct advocates?

Review conflicts and fit with the account owner, then remove unavailable advocates and solve the whole batch again. No customer introduction, invitation or booking is authorized by this ranking.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by deal support. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-advocate-load`.
