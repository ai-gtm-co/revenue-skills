---
name: gtm-audience-transition
description: "Compare an earlier audience with today's eligibility rule and the synced destination. Trace additions, removals, re-entry cooldowns, missing attributes and stale suppressions before a lifecycle or product-led campaign."
---

# Audience change review

Keep three states separate. Rebuild the expected audience from the current facts. Compare it with previous membership to explain movement, then compare it with the recorded destination to identify sync drift. Include explicit non-members.

A block takes priority over scoring. A missing trait does not prove inactivity. Wait out the re-entry interval even if the score has risen. Confirm channel permission and control-group exclusions independently of list membership.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Which destination members should have left the audience?

Rebuild the exclusions and compare each known membership against its destination record. Audience membership cannot supply channel permission or change an experiment assignment.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-journey-collision`.
