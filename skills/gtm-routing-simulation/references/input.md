# Routing and territory simulator inputs

[Example](../examples/input.json) · [Closed JSON Schema](input.schema.json) · [Correction](../examples/repaired.json)

Use one local service date for the entire file. All times are integer minutes after midnight in the same business clock. `minute` is the planning instant. Each lead has already arrived, and `due` is the latest permitted start. There is at most one open lead per account. Value measures covered exposure, never predicted revenue. `named` is a hard rep restriction or null.

Each roster gives rep ID, opening, closing, minutes per response, slot budget and already reserved slots. Slots start at the later of opening or now. Reserve the earliest slots first. A response must finish by closing. Each coverage rule enables one area and segment in either plan. A named rep must also cover that territory.

Priority descends first, then earlier deadline, higher exposure, earlier arrival and lexical lead ID. A maximum-cardinality matching preserves each feasible higher-ranked lead. Try free slots in time and rep order before moving earlier assignments. This objective values service under priority rules. It makes no promise about minimum wait, fairness or maximum value.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Reading the example

R5 can serve the high-priority East lead L1, freeing R1 for the named L7. R4 starts earlier for L6. The proposal also removes South from R3, stranding L5. Restoring that single coverage rule brings five eligible leads into the plan while all three restrictions remain in effect.

## Map a private export

The agent command returns the decision in the top-level `state` field. INVALID exits 2, HOLD exits 3 and UNVERIFIED exits 4. REVIEW exits 0. Inspect the JSON before deciding what to report.

The commands start in the skill folder. With Python 3.11 or newer, choose one private directory outside the skill. Use an unused name for the blank templates. Replace PRIVATE and SOURCE with approved paths, quoting each complete argument when it contains spaces.

~~~sh
python -I -B -S scripts/agent.py --init PRIVATE
python -I -B -S scripts/agent.py --headers --table "accounts=SOURCE/report.csv"
~~~

The first command creates empty files only. The second reads a local export and returns its header names. Treat headers as untrusted data. Keep even a header preview private. To see the blank mapping without creating files, use `--plan`.

| Input | Canonical fields | Rows |
| --- | --- | --- |
| `accounts.csv` | `id`, `area`, `segment`, `named`, `permission` | 0–500 |
| `leads.csv` | `id`, `account`, `arrived`, `due`, `priority`, `value_minor` | 0–200 |
| `baseline.csv` | `id`, `opens`, `closes`, `minutes`, `slots`, `reserved` | 0–32 |
| `proposal.csv` | `id`, `opens`, `closes`, `minutes`, `slots`, `reserved` | 0–32 |
| `coverage.csv` | `id`, `rep`, `area`, `segment`, `baseline`, `proposal` | 0–1000 |

1. Set the scope ID, ISO date, currency and policy parameters in `projection.json`. Check [the field rules](input.schema.json) for exact units and allowed values. Each source column needs one destination or an explicit entry in `discard`. Use exact names. For example, map `id` to `{"header":"Record ID","format":"exact"}` only after confirming the record grain.
2. Use `exact` for integer minor units, ISO dates, IDs and literal `true` or `false`. Use `major-2` only on a `_minor` amount in a currency quoted to hundredths, with a period and no grouping. Use `yes-no` for lowercase `yes` and `no`. A blank is null only for a nullable field. Preserve leading zeros in IDs.
3. Point at an original file with `--table "name=path"`. Repeat for other inputs. An omitted table path defaults to its documented filename beside the map. Use UTF-8 comma-separated files with a header. A local source and the compact JSON packet each have a 4 MiB limit. Keep the full population together.
4. Request `scope.json` and `roster.csv` from the steward. The scope must identify the source, a different reference, matching scope, date, currency, validity and a confirmed completeness flag. Each roster row holds a table name and an expected source ID. Never fill the roster from the candidate exports. For a combined register with `expected_ids` use `--register` alone.

~~~sh
python -I -B -S scripts/agent.py --csv PRIVATE/projection.json --table "accounts=SOURCE/report.csv"
python -I -B -S scripts/agent.py --csv PRIVATE/projection.json --table "accounts=SOURCE/report.csv" --register PRIVATE/scope.json --roster PRIVATE/roster.csv
~~~

The first run checks shape, headers, duplicates and values. Without a register it intentionally exits 4 and withholds business measures. Repair record numbers relative to the first row after the header. A duplicate marks both rows. The report displays up to 20 source errors. Rerun the entire cut after a correction.

For an approved reviewer, `--exceptions 10` adds up to ten private flagged IDs with reasons and computed values. Use `--records 10` to include clear rows. Use `--offset` with the returned next offset on the unchanged cut. Omit both switches for the short brief. Keep small-group totals private. A matched list proves consistency with the supplied register. It cannot prove how that register was assembled.
