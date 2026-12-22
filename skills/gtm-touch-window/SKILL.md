---
name: gtm-touch-window
description: "Check a proposed last-touch campaign credit when identity links, lookback settings or delayed click imports could change the result. Use before recalculating a closed campaign report."
---

# Touchpoint eligibility at close

Require an approved measurement purpose, the same subject and a click no later than the conversion. Filter on when the click was available before selecting the latest occurrence. Keep equal-time campaigns unresolved.

Explain why credit stays unassigned. Neither identity stitching nor proof of incremental lift follows from a last-touch rule.

## Was the last qualifying touch actually available by the reporting cut?

Verify the subject crosswalk, purpose and click receipt with the measurement owner before assigning credit. Keep restricted touches out of attribution and never use the result as contact permission.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by Attribution analyst. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-conversion-revisions`.
