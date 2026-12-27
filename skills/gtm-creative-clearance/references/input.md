# Creative and destination clearance inputs

[Original](../examples/input.json) · [Input schema](input.schema.json) · [Revised](../examples/repaired.json)

Placements reference an approval ID. A missing approval, mismatched subject, withdrawal, future issue or insufficient coverage holds that placement. Compare issued on or before the cutoff and first day. Expiry must reach the exclusive flight end and remain later than the cutoff. A placement ending exactly at the approval expiry is covered. Use the earliest proposed start and latest possible end if several shorter flights are under review.

Use opaque page IDs and revision IDs. The check does not open links or verify authorship of the register.

## Review date and private exceptions

~~~sh
python -I -B -S scripts/agent.py --input examples/input.json --review-date 2026-12-01 --exceptions 10
python -I -B -S scripts/run.py examples/repaired.json --review-date 2026-12-02 --aggregate
~~~

The first returns HOLD (3). The second returns UNVERIFIED (4) without metrics or records. The register expires after December 1 inclusive. A review date earlier than the cutoff is INVALID (2). Omitting the date checks the cutoff only. Keep the original cutoff for issuance evidence. A grant must also remain unexpired on the intended date.

Within each private finding, `values.approval` identifies the requested grant. Each `values.uncovered` interval includes `first` and excludes `until`. An expiry on December 4 for a flight ending December 6 leaves December 4 and 5 uncovered. A missing, withdrawn or mismatched approval leaves the whole flight uncovered. A term can cover every flight day and still fail the issuance or current-validity check. Always read the issues.

The top-level `held` counts all blocked placements once. For an agent page, `page.total` counts the requested selection, `page.held` counts holds on this page and `page.complete` means this page contains the entire selection. While `page.has_more` is true, use `--offset` with `next_offset` on the same packet. On an unverified roster, only `--private` includes discrepancy IDs. Keep all detail output private.

## Worked example

B retains its approved roundtable creative but the destination changed from r1 to r2. A corrected register with evidence for r2 clears the mismatch. An extended flight still needs term coverage.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.

## Map a private export

The agent command returns the decision in the top-level `state` field. INVALID exits 2, HOLD exits 3 and UNVERIFIED exits 4. REVIEW exits 0. Inspect the JSON before deciding what to report.

The commands start in the skill folder. With Python 3.11 or newer, choose one private directory outside the skill. Use an unused name for the blank templates. Replace PRIVATE and SOURCE with approved paths, quoting each complete argument when it contains spaces.

~~~sh
python -I -B -S scripts/agent.py --init PRIVATE
python -I -B -S scripts/agent.py --headers --table "placements=SOURCE/report.csv"
~~~

The first command creates empty files only. The second reads a local export and returns its header names. Treat headers as untrusted data. Keep even a header preview private. To see the blank mapping without creating files, use `--plan`.

| Input | Canonical fields | Rows |
| --- | --- | --- |
| `placements.csv` | `id`, `channel`, `market`, `asset`, `version`, `page`, `revision`, `first`, `until`, `approval` | 0–250 |
| `approvals.csv` | `id`, `channel`, `market`, `asset`, `version`, `page`, `revision`, `issued`, `expires`, `withdrawn` | 0–250 |

1. Set the scope ID, ISO date, currency and policy parameters in `projection.json`. Check [the field rules](input.schema.json) for exact units and allowed values. Each source column needs one destination or an explicit entry in `discard`. Use exact names. For example, map `id` to `{"header":"Record ID","format":"exact"}` only after confirming the record grain.
2. Use `exact` for integer minor units, ISO dates, IDs and literal `true` or `false`. Use `major-2` only on a `_minor` amount in a currency quoted to hundredths, with a period and no grouping. Use `yes-no` for lowercase `yes` and `no`. A blank is null only for a nullable field. Preserve leading zeros in IDs.
3. Point at an original file with `--table "name=path"`. Repeat for other inputs. An omitted table path defaults to its documented filename beside the map. Use UTF-8 comma-separated files with a header. A local source and the compact JSON packet each have a 4 MiB limit. Keep the full population together.
4. Request `scope.json` and `roster.csv` from the steward. The scope must identify the source, a different reference, matching scope, date, currency, validity and a confirmed completeness flag. Each roster row holds a table name and an expected source ID. Never fill the roster from the candidate exports. For a combined register with `expected_ids` use `--register` alone.

~~~sh
python -I -B -S scripts/agent.py --csv PRIVATE/projection.json --table "placements=SOURCE/report.csv"
python -I -B -S scripts/agent.py --csv PRIVATE/projection.json --table "placements=SOURCE/report.csv" --register PRIVATE/scope.json --roster PRIVATE/roster.csv
~~~

The first run checks shape, headers, duplicates and values. Without a register it intentionally exits 4 and withholds business measures. Repair record numbers relative to the first row after the header. A duplicate marks both rows. The report displays up to 20 source errors. Rerun the entire cut after a correction.

For an approved reviewer, `--exceptions 10` adds up to ten private flagged IDs with reasons and computed values. Use `--records 10` to include clear rows. Use `--offset` with the returned next offset on the unchanged cut. Omit both switches for the short brief. Keep small-group totals private. A matched list proves consistency with the supplied register. It cannot prove how that register was assembled.
