---
name: gtm-deal-momentum
description: "Triage open deals using dated buyer meetings, replies, next steps and close-date changes. Surface cooling conversations and quiet deals without leaking later evidence into an earlier review."
---

# Deal momentum

Freeze the review at the stated cut. Compare two adjacent windows of buyer activity. Ignore notes and tasks in buyer counts, and show how many observations were unavailable then.

Review a deal's actual age before calling it quiet. Inspect the number of distinct participating people separately from the number of touches. Flag a missing or overdue next step, slipped date and cooling activity independently. Share the owner queue with the reason and amount for each deal once.

Ask for dated evidence that resolves each exception. Avoid treating repeated internal notes as purchase intent. These flags support inspection, never a change to a buyer's status or a forecast probability by themselves.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## How much recent activity came from buyers rather than internal notes?

Check the last external observation, recording date and next confirmed commitment. Review the age of the cohort. An immature window cannot establish a quiet deal.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-forecast-scenarios`.
