# Usage metering reconciliation inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

Use one inclusive calendar window, one currency and an additive meter. `events.id` is the delivery ID. The immutable upstream key is `producer` plus `event`. `line` references the billing line. `occurred` sets the business window and `received` gates knowledge. Unknown-at-cut counts producer keys with no visible delivery. A replay after the cut cannot change an earlier snapshot. A conflict between visible versions invalidates the amounts for every implicated line and the overall discrepancy.

`billed_units` means total recorded consumption before the allowance. Remove `included` first. Charge up to `tier_units` at `unit_minor`, then the rest at `extra_minor`. Use integer unit prices and positive quantities. Corrections, taxes, currency conversions, minimum commitments and mid-period pricing changes require different models.

## Explain a difference

Reprice both the billed units and the measured units under the same allowance and tiers. `quantity_gap_minor` is the price at billed units minus the amount due on measured usage. `price_gap_minor` is the invoice amount minus the price at billed units. They sum to `delta_minor`. A quantity error inside the allowance still needs a review even if the amount due is unchanged.

For a counterexample, change B1 to 170 billed units and leave the bill at 190. The contractual price at 170 is 190. The measured 175 still cost 200. The entire shortfall of 10 comes from quantity, and no price exception remains.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

Two deliveries of the same platform event count once. A warehouse event with the same local ID has a separate producer and still counts. B1 owes 200 and B2 owes 75. One is under by 10, the other over by 10. Gross disagreement is 20 despite zero net difference.
