# Decide whether the next system can trust this export

[Overview](../README.md) · [Contract index](../SCHEMAS.md) · [Command reference](../workflows/operate.md) · [Weekly intake](../skills/gtm-pipeline-bridge/references/weekly.md)

**Decision owner** — A steward establishes the expected population. A workflow owner explains the exceptions. Keep the exported rows and their independent control under separate custody. Every check here runs locally.

## Start with the account that appears twice

The [first book](../skills/gtm-data-quality/examples/input.json) has eight accounts. The external references `OR-104` and `or-104` differ only in case. They belong to A4 and A5, which carry different territories, owner coverage and permission states.

| Record | Evidence in the original cut | Next decision |
| --- | --- | --- |
| A4 | $220, East, no assigned owner, stale update, unknown permission | Ask the steward for the original account record and current territory owner. |
| A5 | $250, South, owner R3, conflicting external reference | Check whether these are separate accounts before changing identity. |

Count each row once even if it fails several rules. Exposure is $470. The [second fixture](../skills/gtm-data-quality/examples/repaired.json) assigns A4 and changes the reference on A5. Both stable IDs remain. A4 still has unknown permission. Clearing the data-quality rule grants no permission to contact it.

## Use CSVs without losing the control

Set `PRIVATE` to an absolute working directory outside the checkout. Start with a fresh directory and use invented values before mapping authorized records. The supplied control belongs only to the sample.

```sh
python -I -B -S workflows/exports.py --skill gtm-data-quality --templates PRIVATE/tables
python -I -B -S workflows/steward.py data-quality --scope workflows/examples/steward/scope.json --members workflows/examples/steward/members.csv --out PRIVATE/control.json
python -I -B -S workflows/operate.py data-quality --tables PRIVATE/tables --register PRIVATE/control.json --out PRIVATE/review.json --memo
```

1. Open `columns.json`. Keep the canonical keys. Change their values to match the exact CSV headings. Do not send extra fields.
2. Have the steward enumerate every account, owner and segment expected at the cutoff. Use [scope](../workflows/examples/steward/scope.json) and [membership](../workflows/examples/steward/members.csv) as shapes only.
3. Remove A8 from a copy of the CSV without editing the steward list. Expect `UNVERIFIED`. Restore the file before explaining the $470. Use a fresh output path for each retry.
4. For a subsequent comparison, preserve the normalized **input** with `--emit-input` as described in [the export procedure](../workflows/operate.md#replace-the-examples). Never substitute a result memo for an earlier input.

## Work across the revenue cycle

| Handoff | Quantity to reconcile | Why the next person might stop |
| --- | --- | --- |
| Intake to migration | Original IDs, proposed target revision and preserved records | A concurrent edit makes the proposed update stale. |
| Migration to routing | Eligible lead count, reservation count, local opening times | An extra start can still displace an account. |
| Campaign to finance | Allocated plus unassigned cents and the edition originally published | A missing replacement event makes the revised net unreliable. |
| Forecast to management | Mature pairs by series and observations still withheld | A pooled average can conceal a thin segment. |
| Warehouse to delivery | One row per fact and the last confirmed effect | Matching aggregate money can hide fanout. A lost reply can hide a completed write. |

Use each check's own contract. The fictional examples describe separate populations. Do not join them on similar IDs. The [SQL reproduction](../warehouse/fact_review.sql) checks facts individually before summarizing their effect.

## Handoff example

> Hold the account group for the data steward. Two stable IDs share a case-insensitive external reference and carry $470 in total. Confirm current ownership and verify both original IDs after repair. Leave the contact restriction in place.

Store the field map revision, source time, roster authority, previous input digest and the unresolved IDs alongside the handoff. A smaller exception list requires an explanation of every disappearing ID.
