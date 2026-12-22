---
name: gtm-lifecycle-journey
description: "Rehearse an optional lifecycle campaign step at a fixed date. Check membership, withdrawal, activation goals, contact pressure and competing journeys before any follow-up is considered."
---

# Lifecycle journey simulator

Review one optional campaign step at a time. Lock the evaluation date, purpose and channel. Require a fresh preference snapshot for every enrollment. A global restriction or a recorded withdrawal overrides the scheduled follow-up.

Check completion before timing. Show exits, holds, waiting dates and cooling periods separately. Count all recent contacts in the chosen channel across campaigns. If two branches are due, flag the conflict and show the preferred review candidate. Recheck the underlying preference before acting on a later date.

Return a proposed review queue only. Never send a message, reinstate a subscription or use a service message to evade a restriction.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Would a later withdrawal change the next proposed step before it was due?

Recheck the original preference, goal and cross-campaign contact history at the intended review instant. Keep transactional notices outside the optional campaign path.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-contact-eligibility`.
