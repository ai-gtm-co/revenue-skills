---
name: gtm-identity-review
description: "Audit CRM account crosswalks for unverified links, branch collisions and multiple legal entities sharing a proposed master. Use before reviewing deduplication or account merges."
---

# Account identity exceptions

Does the proposed master preserve both legal identity and operating site?

Match on source namespace plus stable record ID. Require a separate steward key for the legal entity and site. A shared domain, similar name or parent company does not prove two branches should merge. Preserve all members of an ambiguous group.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Show conflicts by proposed master and count affected source records once. Keep clean groups available for review. Never perform a merge, issue a new master or silently remove an unmatched row.

Reconcile the source-to-site register and confirm the mapping with its independent owner. The owner is the CRM identity steward. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Could two branches with the same parent have exchanged accounts?

Compare the crosswalk with a separately governed site register. Trace affected and unrelated deals. Keep every member of a conflicted cluster held until the steward resolves it.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-crm-migration`.
