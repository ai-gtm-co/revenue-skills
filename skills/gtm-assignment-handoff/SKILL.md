---
name: gtm-assignment-handoff
description: "Reconcile inbound routing recommendations with actual task ownership, named account coverage and quota credit. Use for cross-territory handoffs, duplicate follow-up and temporary substitutions."
---

# Assignment handoff

Separate the account owner, temporary assignee and quota recipient before looking at CRM tasks. Confirm the coverage end date with operations. A coverage recommendation alone must never transfer credit.

Trace each inbound request to exactly one non-cancelled work item for an eligible contact. Include completed work so a new task cannot silently duplicate it. Inspect all conflicting task IDs and determine which one to retire. Restricted requests must have neither an assignee nor actionable work.

Return held exposure once per request and a proposed owner review. Do not cancel tasks, change credit or contact anyone.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Can the covering representative service this account without receiving its quota credit?

Compare coverage dates to the open duty and reconcile every non-cancelled work item. A temporary routing decision cannot transfer commercial ownership.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-compensation-check`.
