---
name: gtm-crm-vintage
description: "Rebuild a point-in-time opportunity view from an event log or slowly changing CRM dimension. Distinguish backdated edits from ordinary post-meeting changes when validating a historic forecast."
---

# CRM version as of a meeting

Ask for the forecast population and dated revisions. Separate when each revision applies from when it first reached the reporting store. Freeze both dimensions at the meeting. Then advance only the receipt cutoff to isolate backdated changes.

Give the forecast owner the then-known version, the corrected historical version and today’s version separately. Do not overwrite the meeting record.

## Which opportunity version could the team have seen at the meeting?

Verify the source versions and warehouse receipts, then compare the original meeting snapshot with the backdated history. Preserve both source clocks. Never backfill a later observation into the original forecast.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by CRM data stewardship. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-rate-vintage`.
