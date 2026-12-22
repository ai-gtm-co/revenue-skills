---
name: gtm-site-resolution
description: "Resolve an account research row against active CRM sites when a parent domain is shared. Use domain, operating region and site ID together before attaching a signal. Do not use this to merge contacts."
---

# Account and site resolution

Ask for a current site roster and an export of proposed matches. Compare the normalized domain within the operating region. Where the source names a site, require that exact branch. Preserve separate branches even when the account is the same.

Inspect collisions and unverified proposals before the research queue is ranked. A domain found at one site cannot supply evidence for the entire account.

## Can two locations share the same evidence?

Ask the CRM steward for the operating site and confirm the proposed account against its active branch. A resolved site supplies no permission to contact the account.

## Run a review

Read the [input contract](references/input.md) and [schema](references/input.schema.json). From this folder, run the example, compare it with the revised packet and inspect a missing-record case.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Pass an approved local JSON file instead of `--demo`. Compare two packets with `scripts/compare.py --before first.json --after second.json`. Use `--aggregate` to omit record IDs. See the [decision card](references/decision.json) for the measures.

Return the scoped result, the first blocker and the next evidence needed by CRM data stewardship. Withhold conclusions when the population or a required join cannot be verified. REVIEW requires human judgment. No external action is authorized. For the adjacent check see `gtm-source-refresh`.
