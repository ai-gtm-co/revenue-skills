---
name: gtm-routing-simulation
description: "Simulate lead routing before changing territories, hours or capacity. Use for named-account protection, exclusions, time-boxed inbound service, coverage gaps and rep reassignment previews."
---

# Routing and territory simulator

Use explicit offsets for every local arrival, due time and shift boundary. Preserve named assignments and existing reservations. Show affected areas, missed starts, absences and displaced leads alongside coverage exposure. Compare staffing before and after.

With the full repository, run `python -I -B -S workflows/operate.py routing-simulation --demo --memo` at its root. Keep the complete local JSON with `--out` at a fresh private path. The standalone workflow below uses just this unit.

Compare two maps at one planning minute. Work from one canonical request per account and keep named ownership fixed. No simulation grants permission to contact anyone.

1. Count exclusions first. Unknown and denied permissions are excluded in both plans. Never send them to overflow.
2. Explain each lost assignment by coverage, deadline, named owner or contention. Identify the first workable minute for each proposed response.
3. Compare who gains and who loses, even if total capacity increases. Review changed representatives separately. Preserve a preferred lead's service when moving it to a different valid slot can fit another request.
4. Run a minimal alternative before recommending a staffing or territory change. Return the two plans side by side without writing assignments.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Does the additional slot cost an existing customer its only valid owner?

Restore the first missing territory edge and compare gains and displaced leads before adding headcount. Preserve the named account and contact exclusion rules in both plans.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-assignment-handoff`.
