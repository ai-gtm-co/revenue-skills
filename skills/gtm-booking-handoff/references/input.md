# Signed order handoff input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

- **deals** uses `id` (stable ID), `account` (stable ID), `revision` (stable ID), `amount` (minor units).
- **orders** uses `id` (stable ID), `deal` (stable ID), `account` (stable ID), `revision` (stable ID), `signed` (ISO date or null), `start` (ISO date), `owner` (stable ID or null).
- **lines** uses `id` (stable ID), `order` (stable ID), `amount` (minor units).

Each deal expects one current signed order. Historical orders can remain in the input. An order must have at least one line, an implementation owner and a signed date no later than the cut or service start. The net sum of its lines must match the won amount exactly.

## Challenge the result

O1 is short 500 units even though it has an owner. The corrected order line closes the difference. The already matched O2 remains visible on both runs.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Read the detailed result from scripts/run.py

The complete packet must match `gtm-booking-handoff/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.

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
| `deals.csv` | `id`, `account`, `revision`, `amount` | 0–5000 |
| `orders.csv` | `id`, `deal`, `account`, `revision`, `signed`, `start`, `owner` | 0–5000 |
| `lines.csv` | `id`, `order`, `amount` | 0–5000 |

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
