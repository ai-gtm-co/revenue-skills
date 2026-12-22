---
name: gtm-campaign-attribution
description: "Allocate opportunity value across eligible marketing campaigns with a fixed lookback. Use for multi-touch pipeline reconciliation and unattributed opportunities."
---

# Campaign credit reconciliation

Keep an unattributed bucket and list ineligible, repeated, late and out-of-window touches separately. Reconcile the total with the opportunity population. An attribution rule cannot prove incremental demand.

With the full repository, run `python -I -B -S workflows/operate.py campaign-attribution --demo --memo` at its root. Keep the complete local JSON with `--out` at a fresh private path. The standalone workflow below uses just this unit.

Do the reported campaign credits add back to opportunity value?

Choose the opportunity creation date as the anchor. Deduplicate campaign membership before allocating. Identify unmatched pipeline separately. Keep influence, source and experimental lift distinct.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Report allocated and unattributed amounts, plus the residual. Show one affected opportunity to the reviewer. Explain the weighting convention and how repeated touches are treated. Do not infer causation.

Trace unattributed opportunities to their account and event timestamps before considering a model change. The owner is marketing operations. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Who gets the residual cent when two eligible touches tie?

Trace one opportunity and each eligible campaign. Reassign the same budget under a second credit rule. Conserved credit explains bookkeeping. It cannot establish incremental impact.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-incrementality`.
