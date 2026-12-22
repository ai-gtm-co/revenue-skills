---
name: gtm-spend-efficiency
description: "Reconcile acquisition spend against distinct new customer wins over a fixed observation horizon. Use to find immature CAC cohorts and missing spend coverage."
---

# Acquisition cost by cohort

Which acquisition costs can the team compare at the same maturity?

Align spend to the acquisition cohort. Count a first customer win once across channels. Declare the cost basis, attribution convention and horizon. Keep immature groups and zero-win spend visible even if they cannot support a unit cost.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Show mature spend, distinct wins, blended mature cost per win and immature exposure. A blended cost includes the spend of mature zero-win groups. Do not convert this accounting view into an incremental return estimate.

Reconcile included costs and wait for the same observation horizon before comparing channels. The owner is growth operations. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Does the apparent acquisition improvement survive the same follow-up horizon?

Freeze spend and wins by cohort. Inspect the last immature cohort again after its full conversion window. A cohort with no wins has no finite acquisition cost. Keep it visible.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-funnel-cohorts`.
