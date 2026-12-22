---
name: gtm-reference-rights
description: "Review a proposed reference call, public case study or internal proof point against a dated customer grant. Check permitted scope, expiration, explicit refusal and withdrawal."
---

# Customer proof permissions

Select the specific proof point and the exact grant the proposal relies on. Match the advocate, story edition, market, audience and channel. Compare the proposed use date with the grant window, including withdrawals effective by that day.

Keep denials distinct from missing verification. An author’s permission for a case study cannot justify a reference call, and a private conversation cannot be repurposed as a public quote.

## Does this grant cover this exact version and use?

Ask the advocacy owner to check the current grant, explicit opt-outs, audience and planned use date. An eligibility check is never consent to make contact or publish. Reconfirm the exact use before acting.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by customer advocacy. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-outcome-basis`.
