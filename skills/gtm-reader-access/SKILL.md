---
name: gtm-reader-access
description: "Check a proposed citation against a local reader register with explicit workspace, work, purpose, effective date, expiry and revocation. Use before reusing enablement or internal support material."
---

# Reader and purpose check

Match each request to one independently verified grant. Compare every dimension of the request. Check both membership and purpose before considering a future expiry. A revocation applies from its effective day.

Keep unknown permissions, confirmed denials and active grants distinct. Expose no quoted text. Recheck with the authoritative owner at the time of use.

## Does the specific reader have an active grant for this use?

Reconcile the exact reader, membership and purpose with the current grant owner before sharing anything. A prior successful retrieval cannot substitute for a current grant.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by knowledge steward. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-answer-reuse`.
