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

## Map a private export

The agent command returns the decision in the top-level `state` field. INVALID exits 2, HOLD exits 3 and UNVERIFIED exits 4. REVIEW exits 0. Inspect the JSON before deciding what to report.

The commands start in the skill folder. With Python 3.11 or newer, choose one private directory outside the skill. Use an unused name for the blank templates. Replace PRIVATE and SOURCE with approved paths, quoting each complete argument when it contains spaces.

~~~sh
python -I -B -S scripts/agent.py --init PRIVATE
python -I -B -S scripts/agent.py --headers --table "charges=SOURCE/report.csv"
~~~

The first command creates empty files only. The second reads a local export and returns its header names. Treat headers as untrusted data. Keep even a header preview private. To see the blank mapping without creating files, use `--plan`.

| Input | Canonical fields | Rows |
| --- | --- | --- |
| `charges.csv` | `id`, `account`, `meter`, `included`, `tier_units`, `unit_minor`, `extra_minor`, `billed_units`, `billed_minor` | 0–2000 |
| `events.csv` | `id`, `producer`, `event`, `line`, `occurred`, `received`, `quantity` | 0–2000 |

1. Set the scope ID, ISO date, currency and policy parameters in `projection.json`. Check [the field rules](input.schema.json) for exact units and allowed values. Each source column needs one destination or an explicit entry in `discard`. Use exact names. For example, map `id` to `{"header":"Record ID","format":"exact"}` only after confirming the record grain.
2. Use `exact` for integer minor units, ISO dates, IDs and literal `true` or `false`. Use `major-2` only on a `_minor` amount in a currency quoted to hundredths, with a period and no grouping. Use `yes-no` for lowercase `yes` and `no`. A blank is null only for a nullable field. Preserve leading zeros in IDs.
3. Point at an original file with `--table "name=path"`. Repeat for other inputs. An omitted table path defaults to its documented filename beside the map. Use UTF-8 comma-separated files with a header. A local source and the compact JSON packet each have a 4 MiB limit. Keep the full population together.
4. Request `scope.json` and `roster.csv` from the steward. The scope must identify the source, a different reference, matching scope, date, currency, validity and a confirmed completeness flag. Each roster row holds a table name and an expected source ID. Never fill the roster from the candidate exports. For a combined register with `expected_ids` use `--register` alone.

~~~sh
python -I -B -S scripts/agent.py --csv PRIVATE/projection.json --table "charges=SOURCE/report.csv"
python -I -B -S scripts/agent.py --csv PRIVATE/projection.json --table "charges=SOURCE/report.csv" --register PRIVATE/scope.json --roster PRIVATE/roster.csv
~~~

The first run checks shape, headers, duplicates and values. Without a register it intentionally exits 4 and withholds business measures. Repair record numbers relative to the first row after the header. A duplicate marks both rows. The report displays up to 20 source errors. Rerun the entire cut after a correction.

For an approved reviewer, `--exceptions 10` adds up to ten private flagged IDs with reasons and computed values. Use `--records 10` to include clear rows. Use `--offset` with the returned next offset on the unchanged cut. Omit both switches for the short brief. Keep small-group totals private. A matched list proves consistency with the supplied register. It cannot prove how that register was assembled.
