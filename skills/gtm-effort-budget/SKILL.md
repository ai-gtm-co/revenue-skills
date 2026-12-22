---
name: gtm-effort-budget
description: "Cost an operational review from intake through follow-up. Separate hands-on seconds, one-time setup, compute and elapsed waits. Keep refusals and right-censored work visible when comparing an automation with its manual process."
---

# Cost of a complete review

Count requests before looking at outcomes. Include rejected and unserved demand. Agree the review cutoff, rate, setup boundary and currency. A missing status and a verified pending state are different problems.

Report active time by activity and one setup charge across the cohort. Keep waiting in calendar minutes. Identify which follow-ups would make a final unit cost defensible. Preserve the cost of obtaining those answers.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Was the extra cost new work or just time waiting?

Find the final status of each pending or missing request and record the work needed to obtain it. A shorter queue after dropping refusals cannot establish a saving.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-automation-payback`.
