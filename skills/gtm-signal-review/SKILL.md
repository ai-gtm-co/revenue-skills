---
name: gtm-signal-review
description: "Rank accounts for internal investigation using time-decayed observations, independent source groups and explicit counterevidence. Use for trigger monitoring, ICP reviews or account planning without outbound activity."
---

# Buying signal review

Use a dated research cut and pre-agreed scoring rules. Assign every observation to the original source. Syndicated copies do not create independent evidence. Keep negative evidence in the explanation even when the account makes the shortlist.

Report positive and contrary points separately, the independent count and most influential observation per direction and origin. Challenge the result by removing the strongest origin. Label a fragile result explicitly. Only the evidence needed for the next internal investigation belongs in the brief.

A score is a priority for research. It cannot establish consent, buyer intent, probability of a win or permission for outreach.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Which account loses its research priority when one origin is removed?

Inspect the contrary evidence and request corroboration from a different primary origin. Interest is a research hypothesis and conveys no permission for outreach.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-enrichment-plan`.
