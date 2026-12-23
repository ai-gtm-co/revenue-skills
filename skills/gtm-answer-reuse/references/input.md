# Answer reuse and invalidation inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Join drafts and current by answer ID. Each cue identifies the approved question meaning and rule set, including accepted aliases. Carry opaque reader identity, workspace, purpose, work and edition with both rows. Use hashes of the whole note and cited sentence. checked records the draft review. confirmed records whether that earlier review can be substantiated.

The age limit is exclusive. Rewrite has priority over reparse, which has priority over refreshing a citation. RECITE means prepare a fresh citation for a human. No decision supplies or transmits answer text.

## Worked example

After review, A has identical content and a changed extraction rule. B is a candidate for reuse. C has an earlier edition, and E needs a fresh citation because its review is ten days old. D and F still require independent access and edition checks.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.

## Map a private export

The agent command returns the decision in the top-level `state` field. INVALID exits 2, HOLD exits 3 and UNVERIFIED exits 4. REVIEW exits 0. Inspect the JSON before deciding what to report.

The commands start in the skill folder. With Python 3.11 or newer, choose one private directory outside the skill. Use an unused name for the blank templates. Replace PRIVATE and SOURCE with approved paths, quoting each complete argument when it contains spaces.

~~~sh
python -I -B -S scripts/agent.py --init PRIVATE
python -I -B -S scripts/agent.py --headers --table "drafts=SOURCE/report.csv"
~~~

The first command creates empty files only. The second reads a local export and returns its header names. Treat headers as untrusted data. Keep even a header preview private. To see the blank mapping without creating files, use `--plan`.

| Input | Canonical fields | Rows |
| --- | --- | --- |
| `drafts.csv` | `id`, `work`, `edition`, `workspace`, `reader`, `purpose`, `cue`, `rule`, `body_hash`, `quote_hash`, `checked`, `confirmed` | 0–128 |
| `current.csv` | `id`, `work`, `edition`, `workspace`, `reader`, `purpose`, `cue`, `rule`, `body_hash`, `quote_hash` | 0–128 |

1. Set the scope ID, ISO date, currency and policy parameters in `projection.json`. Check [the field rules](input.schema.json) for exact units and allowed values. Each source column needs one destination or an explicit entry in `discard`. Use exact names. For example, map `id` to `{"header":"Record ID","format":"exact"}` only after confirming the record grain.
2. Use `exact` for integer minor units, ISO dates, IDs and literal `true` or `false`. Use `major-2` only on a `_minor` amount in a currency quoted to hundredths, with a period and no grouping. Use `yes-no` for lowercase `yes` and `no`. A blank is null only for a nullable field. Preserve leading zeros in IDs.
3. Point at an original file with `--table "name=path"`. Repeat for other inputs. An omitted table path defaults to its documented filename beside the map. Use UTF-8 comma-separated files with a header. A local source and the compact JSON packet each have a 4 MiB limit. Keep the full population together.
4. Request `scope.json` and `roster.csv` from the steward. The scope must identify the source, a different reference, matching scope, date, currency, validity and a confirmed completeness flag. Each roster row holds a table name and an expected source ID. Never fill the roster from the candidate exports. For a combined register with `expected_ids` use `--register` alone.

~~~sh
python -I -B -S scripts/agent.py --csv PRIVATE/projection.json --table "drafts=SOURCE/report.csv"
python -I -B -S scripts/agent.py --csv PRIVATE/projection.json --table "drafts=SOURCE/report.csv" --register PRIVATE/scope.json --roster PRIVATE/roster.csv
~~~

The first run checks shape, headers, duplicates and values. Without a register it intentionally exits 4 and withholds business measures. Repair record numbers relative to the first row after the header. A duplicate marks both rows. The report displays up to 20 source errors. Rerun the entire cut after a correction.

For an approved reviewer, `--exceptions 10` adds up to ten private flagged IDs with reasons and computed values. Use `--records 10` to include clear rows. Use `--offset` with the returned next offset on the unchanged cut. Omit both switches for the short brief. Keep small-group totals private. A matched list proves consistency with the supplied register. It cannot prove how that register was assembled.
