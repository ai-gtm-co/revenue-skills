---
name: gtm-schema-impact
description: "Compare source and proposed field contracts for deleted columns, unit changes, nullability and type drift. Trace affected metrics and downstream jobs through declared dependencies before a CRM or warehouse migration."
---

# Downstream schema impact

Compare exported field definitions at a fixed revision, one stable key at a time. Include units even when the data type does not change. Attach metric owners and all known consumers. Consider undeclared dependencies unknown.

Identify the originating fields of each hold. Count each consumer once even if multiple affected paths converge. A corrected mapping should retain its original units or explicitly migrate every consumer first.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Which consumers will misread the same integer after a unit change?

Review the source field, old units and every dependent owner before changing the contract. A passing type check cannot detect a changed metric definition.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-metric-contract`.
