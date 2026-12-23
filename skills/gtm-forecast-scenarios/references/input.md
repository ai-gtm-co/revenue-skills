# Forecast scenarios inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

`wins` contains booked deals from `start` through the review date, with their recorded dates. `deals` contains open deals and their current expected close dates. Open deals expected after `end` stay out. Overdue deals remain held. `history` has one row per different opportunity at snapshot time. Its `horizon` must be exactly as far away as `end` is from the current cut. Include every opportunity in that cohort, even when still open. Require comparable population rules and stage definitions. `open` has null result dates. Resolved outcomes require both dates. A known win after its own horizon is a miss for that horizon.

Only cohorts whose horizon passed by the cut contribute. With w known timely wins, k known outcomes and n mature trials, use w/k for the central scenario when k meets `minimum`. Missing observations contribute zero through one possible win each. Subtract `stress_bps` from w/n for downside and add it to (w+n-k)/n for upside. Clamp rates to 0 through 10,000 basis points. Round rates, then each deal in minor units, half away from zero. With insufficient support use a full zero-to-face range and no point. Dates use inclusive endpoints. Count only visible wins. An unavailable booked amount is excluded and flagged.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

The four booked deals contribute 140,000. P3 closes in January. The other four deals use three known outcomes per stage, including two timely proposal wins and one discovery win. Two mature outcomes are unknown and one cohort has yet to mature. Changing the evidence in the alternative is a distinct scenario, never a revision of the original cut.

## Map a private export

The agent command returns the decision in the top-level `state` field. INVALID exits 2, HOLD exits 3 and UNVERIFIED exits 4. REVIEW exits 0. Inspect the JSON before deciding what to report.

The commands start in the skill folder. With Python 3.11 or newer, choose one private directory outside the skill. Use an unused name for the blank templates. Replace PRIVATE and SOURCE with approved paths, quoting each complete argument when it contains spaces.

~~~sh
python -I -B -S scripts/agent.py --init PRIVATE
python -I -B -S scripts/agent.py --headers --table "deals=SOURCE/report.csv"
~~~

The first command creates empty files only. The second reads a local export and returns its header names. Treat headers as untrusted data. Keep even a header preview private. To see the blank mapping without creating files, use `--plan`.

| Input | Canonical fields | Rows |
| --- | --- | --- |
| `deals.csv` | `id`, `account`, `stage`, `amount_minor`, `opened`, `close`, `next_step`, `pushes` | 0–2000 |
| `history.csv` | `id`, `stage`, `snapshot`, `horizon`, `outcome`, `resolved`, `recorded` | 0–2000 |
| `wins.csv` | `id`, `account`, `amount_minor`, `won`, `recorded` | 0–2000 |

1. Set the scope ID, ISO date, currency and policy parameters in `projection.json`. Check [the field rules](input.schema.json) for exact units and allowed values. Each source column needs one destination or an explicit entry in `discard`. Use exact names. For example, map `id` to `{"header":"Record ID","format":"exact"}` only after confirming the record grain.
2. Use `exact` for integer minor units, ISO dates, IDs and literal `true` or `false`. Use `major-2` only on a `_minor` amount in a currency quoted to hundredths, with a period and no grouping. Use `yes-no` for lowercase `yes` and `no`. A blank is null only for a nullable field. Preserve leading zeros in IDs.
3. Point at an original file with `--table "name=path"`. Repeat for other inputs. An omitted table path defaults to its documented filename beside the map. Use UTF-8 comma-separated files with a header. A local source and the compact JSON packet each have a 4 MiB limit. Keep the full population together.
4. Request `scope.json` and `roster.csv` from the steward. The scope must identify the source, a different reference, matching scope, date, currency, validity and a confirmed completeness flag. Each roster row holds a table name and an expected source ID. Never fill the roster from the candidate exports. For a combined register with `expected_ids` use `--register` alone.

~~~sh
python -I -B -S scripts/agent.py --csv PRIVATE/projection.json --table "deals=SOURCE/report.csv"
python -I -B -S scripts/agent.py --csv PRIVATE/projection.json --table "deals=SOURCE/report.csv" --register PRIVATE/scope.json --roster PRIVATE/roster.csv
~~~

The first run checks shape, headers, duplicates and values. Without a register it intentionally exits 4 and withholds business measures. Repair record numbers relative to the first row after the header. A duplicate marks both rows. The report displays up to 20 source errors. Rerun the entire cut after a correction.

For an approved reviewer, `--exceptions 10` adds up to ten private flagged IDs with reasons and computed values. Use `--records 10` to include clear rows. Use `--offset` with the returned next offset on the unchanged cut. Omit both switches for the short brief. Keep small-group totals private. A matched list proves consistency with the supplied register. It cannot prove how that register was assembled.
