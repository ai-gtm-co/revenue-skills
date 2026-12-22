# CRM data quality inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

`accounts` uses a stable row ID separate from `external`, the CRM match key. External key comparison is case-insensitive. Use null for absent external, area, owner or segment values. `permission` must be allow, deny or unknown. A denied or unknown preference is meaningful data. Never turn it into a positive grant to improve a quality score.

`owners` maps each owner to one current area. `segments` contains the valid product segments and an enabled flag. Freshness includes both endpoints from zero through `max_age_days`. Completeness covers four mandatory fields. Duplicate and validity rates use all rows as their denominator. A missing key is never counted as unique. Account exposure is a row-grain total until the identity dispute is resolved.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

A4 lacks an owner, is stale and shares a key with A5. Both members require review. Their combined exposure is 47,000 minor units, even though several rules fired. The corrected pair carries separate steward-approved keys and a fresh owner assignment.
