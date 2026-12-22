---
name: gtm-backfill-budget
description: "Plan a dry-run warehouse backfill in dependency order with revision checks, a fixed time window and compute credits. Stop before ambiguous writes, drifted revisions or downstream tasks with unresolved inputs."
---

# Backfill window planner

Choose non-overlapping targets and a dependency graph for one operator lane. Bind each task to the expected destination revision and its observed receipt. Review previously verified completions before allocating new work. Require lookup for an unknown result and a fresh plan for changed revisions.

Walk the proposed order. Inspect blocked descendants and both limits. A step proposed earlier in the sequence still requires a confirmed readback before anyone may rely on it. This is a planning exercise only.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## What has to clear before the report can be rebuilt?

Resolve the original receipt, compare exact revisions and reserve both time and compute for downstream checks. Planned predecessors must be confirmed at execution. This sequence issues no writes.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-schema-impact`.
