# Lead response clock input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

Parameters include `cut_minute` (UTC minute), `target_minutes` (positive integer).

- **leads** uses `id` (stable ID), `queue` (stable ID), `arrived` (UTC minute).
- **shifts** uses `id` (stable ID), `queue` (stable ID), `start` (UTC minute), `end` (UTC minute).
- **replies** uses `id` (stable ID), `lead` (stable ID), `at` (UTC minute), `kind` (bot / human).

All minute values are integer offsets from midnight UTC on as_of. Use a single cut and half-open staffed windows [start, end). A response exactly at the target is on time. An unanswered lead at the target needs attention now. Missing or overlapping shift coverage stops the report.

## Challenge the result

A bot acknowledges L1 almost immediately. The human response takes 20 staffed minutes around a closure. L2 has waited 30 staffed minutes without a human reply. Restoring its verified minute 650 reply clears the hold.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Read the detailed result from scripts/run.py

The complete packet must match `gtm-lead-response/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.

## Read the private queue

Order open cases by staffed wait, then inspect late replies. OPEN_OVERDUE is strictly past the staffed limit. DUE_NOW is on that limit with no human reply. Both need attention. A human reply exactly at the target is on time.

The due_at field is the first UTC minute when the staffed target is reached. Shift gaps pause the clock. A null deadline means the supplied shifts cannot establish it. A null shift_at_cut identifies a closed desk. The human_event value links to the first qualifying reply. The field minutes_late includes only staffed minutes beyond the target. Do not assume a named person has accepted the work.

## Map a private export

The agent command returns the decision in the top-level `state` field. INVALID exits 2, HOLD exits 3 and UNVERIFIED exits 4. REVIEW exits 0. Inspect the JSON before deciding what to report.

The commands start in the skill folder. With Python 3.11 or newer, choose one private directory outside the skill. Use an unused name for the blank templates. Replace PRIVATE and SOURCE with approved paths, quoting each complete argument when it contains spaces.

~~~sh
python -I -B -S scripts/agent.py --init PRIVATE
python -I -B -S scripts/agent.py --headers --table "leads=SOURCE/report.csv"
~~~

The first command creates empty files only. The second reads a local export and returns its header names. Treat headers as untrusted data. Keep even a header preview private. To see the blank mapping without creating files, use `--plan`.

| Input | Canonical fields | Rows |
| --- | --- | --- |
| `leads.csv` | `id`, `queue`, `arrived` | 0–5000 |
| `shifts.csv` | `id`, `queue`, `start`, `end` | 0–5000 |
| `replies.csv` | `id`, `lead`, `at`, `kind` | 0–5000 |

1. Set the scope ID, ISO date, currency and policy parameters in `projection.json`. Check [the field rules](input.schema.json) for exact units and allowed values. Each source column needs one destination or an explicit entry in `discard`. Use exact names. For example, map `id` to `{"header":"Record ID","format":"exact"}` only after confirming the record grain.
2. Use `exact` for integer minor units, ISO dates, IDs and literal `true` or `false`. Use `major-2` only on a `_minor` amount in a currency quoted to hundredths, with a period and no grouping. Use `yes-no` for lowercase `yes` and `no`. A blank is null only for a nullable field. Preserve leading zeros in IDs.
3. Point at an original file with `--table "name=path"`. Repeat for other inputs. An omitted table path defaults to its documented filename beside the map. Use UTF-8 comma-separated files with a header. A local source and the compact JSON packet each have a 4 MiB limit. Keep the full population together.
4. Request `scope.json` and `roster.csv` from the steward. The scope must identify the source, a different reference, matching scope, date, currency, validity and a confirmed completeness flag. Each roster row holds a table name and an expected source ID. Never fill the roster from the candidate exports. For a combined register with `expected_ids` use `--register` alone.

~~~sh
python -I -B -S scripts/agent.py --csv PRIVATE/projection.json --table "leads=SOURCE/report.csv"
python -I -B -S scripts/agent.py --csv PRIVATE/projection.json --table "leads=SOURCE/report.csv" --register PRIVATE/scope.json --roster PRIVATE/roster.csv
~~~

The first run checks shape, headers, duplicates and values. Without a register it intentionally exits 4 and withholds business measures. Repair record numbers relative to the first row after the header. A duplicate marks both rows. The report displays up to 20 source errors. Rerun the entire cut after a correction.

For an approved reviewer, `--exceptions 10` adds up to ten private flagged IDs with reasons and computed values. Use `--records 10` to include clear rows. Use `--offset` with the returned next offset on the unchanged cut. Omit both switches for the short brief. Keep small-group totals private. A matched list proves consistency with the supplied register. It cannot prove how that register was assembled.
