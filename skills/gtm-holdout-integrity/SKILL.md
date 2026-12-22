---
name: gtm-holdout-integrity
description: "Audit an account or user holdout for shared households, linked account spillover, cross-arm exposure and missing follow-up. Use before interpreting lift or campaign contribution. Keep the original treatment labels fixed."
---

# Experiment exposure audit

Reconstruct assignment before reading conversions. Connect everyone sharing an account or a confirmed spillover link, including transitive links. Inventory overlapping campaigns during the observation window. Check that follow-up covers everyone, including people who were never reached.

A clean count by arm can conceal a mixed account or an exposure in the holdout. Keep a contaminated unit in its assigned arm and show each failure. Correct a linkage only when independent evidence shows it was wrong. Do not delete inconvenient exposures.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Did a balanced split leave the two audiences independent?

Audit the shared account links, journey source tags and end-of-window coverage in both arms. Retain the original labels even when exposure disagrees.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-campaign-margin`.
