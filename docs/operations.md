# From a CRM export to a review queue

[Revenue Skills](../README.md) · [Field templates](templates.md) · [Storage and access](../SECURITY.md) · [Connected reviews](routes.md)

Use a full checkout and Python 3.12 or newer. Run these commands from the repository root. The examples are fictional. Use a private, unsynced parent folder outside all repositories for your own files. Choose new names for outputs. Any command that returns `HOLD` exits with code 3, even when the output file was saved correctly.

A JSON export with another page or a total that disagrees with the record array needs reconciliation. Combine all pages for the same query and cutoff, then verify the count against the source. The reader stops on broken CSV quoting. Correct the export before retrying.

## One file, one decision

For an internal meeting, [pipeline](pipeline-call.md) separates calendar, ownership and financial checks. It can surface overdue dates when the file lacks currency. [Inbound](standup.md) keeps contact restrictions and ownership disputes visible on the raw lead file. [Week](week.md) matches two sets of opportunities and separates stage selection from changes in value. Each produces an aggregate response and can save private JSON with coverage alongside evidence.

Keep the original exports. A mapped four-column leads table omits restriction fields and cannot serve as a contact list. The original triage CSV below is a repair list. Keep its console coverage with it. An empty or short list can mean a check was unavailable.

**Which open deals need attention before the forecast call?** Export the open pipeline at one cutoff, one row per opportunity. Include the stable ID, owner, stage, amount, currency and close date. Omit notes and buyer details.

~~~sh
python -I -B -S ops.py triage examples/ops/open-deals.csv --as-of 2026-12-01 --out ../exceptions.csv
~~~

The [example export](../examples/ops/open-deals.csv) has five rows. Four need review.

| Record | Why it appears | Who should act |
| --- | --- | --- |
| D-03 | The close date has passed. | R-2 checks the buyer's timeline before changing the forecast. |
| D-08 | The owner is blank. | The routing desk confirms the assignment. |
| D-19, twice | Two rows claim the same deal. | R-2 checks whether a joined report multiplied the deal. Keep both rows visible until reconciled. |

Use `--as-of` for the local date of your export. The suggested review date is one calendar day later. Triage checks each deal against the CRM outcome flags and the same stage rules as the seller workspace. Only open, uniquely identified records can enter the overdue queue. It lists missing columns separately from row exceptions. A zero count with missing columns leaves those checks outstanding. Population stays unverified until you supply independent controls.

## What can I run with this file?

~~~sh
python -I -B -S ops.py inspect examples/ops/open-deals.csv
python -I -B -S ops.py targets deal-momentum
python -I -B -S ops.py inspect ../open.xlsx --sheet 2 --header-row 3 --target pipeline-review --plan ../pipeline.json
~~~

`inspect` ranks up to eight table matches across 105 typed skills and companion formats. It reports missing and ambiguous fields and the other inputs each check needs. A full column match only establishes structural fit. Try `--target weekly-close` to check the deal ID, stage, amount, currency and close date. Add `--headers` only where the names are safe to display. A named target shows blank counts, duplicate ID occurrences and conversion problems before you write a new file.

### Common layouts

The table shows common patterns. A report builder can rename columns, add joins or omit currency. The [offline check](../checks/check_ops.py) exercises the following layouts with invented records.

| Export | Typical headers | Check before mapping |
| --- | --- | --- |
| Deal view | `Record ID`, `Deal stage`, `Amount`, `Deal currency`, `Close date` | Use the original amount in the deal currency. |
| Opportunity object | `Id`, `StageName`, `Amount`, `CurrencyIsoCode`, `CloseDate` | Preserve the original identifier, including case and leading zeros. |
| Multi-object report | `Deal - ID`, `Deal - Value`, `Deal - Stage`, `Deal - Expected close date` | A linked organization's value is a different field. |
| Sales module | `Record Id`, `Stage`, `Closing Date`, `Amount` | Confirm regional date and decimal conventions. |
| Entity table | `opportunityid`, `estimatedvalue`, `estimatedclosedate`, `salesstagecode` | Resolve stage codes and currency references from the approved lookup. Resolve a currency record ID to its ISO code before conversion. |

For a contact, account or lead export, use `--target contacts`, `accounts` or `leads` to prepare a small staging table. For a specific skill, use the exact table name from `targets`, for example `gtm-data-quality/accounts`. To select your own columns, use `--fields deal_id,owner,renewal_day` instead of `--target`. Fill unmatched sources with their exact header text. Custom output has no business rule validation.

### Read the plan once, reuse it on the next cut

The saved JSON contains input headers, reader settings, alternatives and one mapping per output field. Edit only `fields`. The fields below illustrate individual entries in a plan. Keep the other required fields.

~~~json
{
  "deal_id": {"from": "Opportunity key", "format": "text"},
  "stage": {"from": "Sales phase", "format": "stage", "lookup": {"10": "discovery", "20": "qualified"}},
  "amount_minor": {"from": "Value", "format": "major-2-comma"},
  "currency": {"constant": "EUR", "format": "currency"},
  "close_date": {"from": "Decision due", "format": "dmy"}
}
~~~

Use a constant only for a documented invariant such as a single-currency report. Never manufacture a missing record ID or owner. Review all excluded columns. A lookup must cover every nonblank value. Confirm that stage labels match the receiving policy. Numeric codes require translation when using `stage`. A changed header set, workbook layout or delimiter requires another inspection. Column order can change.

| Format | Use |
| --- | --- |
| `text`, `integer`, `yes-no` | Preserve identifiers, read nonnegative whole units or normalize explicit boolean values. |
| `major-2`, `major-2-grouped`, `major-2-comma` | Convert `1320.45`, `1,320.45` or `1.320,45` respectively to exact two-decimal storage units. No rounding or exchange conversion. |
| `major-0`, `major-3` | Explicit zero or three decimal places. Separate currency scales before converting. Confirm the downstream policy supports the scale. |
| `iso-calendar` | Accept a date or a timestamp such as `2026-12-31T23:00:00-06:00`. Keep the date as supplied. Normalize time zones before mapping if the reporting calendar differs. |
| `iso-date`, `mdy`, `dmy`, `dmy-dot` | Use `2026-12-31`, `12/31/2026`, `31/12/2026` or `31.12.2026`. |
| `sheet-date`, `iso-day-of-timestamp` | Convert a whole worksheet serial using the workbook epoch, or keep the calendar day as written in an ISO timestamp. Convert time zones upstream if necessary. |

~~~sh
python -I -B -S ops.py triage ../open.xlsx --as-of 2026-12-01 --plan ../pipeline.json --out ../desk.csv
python -I -B -S ops.py inspect ../deals.csv --target weekly-close --plan ../weekly.json
python -I -B -S ops.py convert ../deals.csv --plan ../weekly.json --approve --out ../current.csv
~~~

`--approve` confirms your local mapping. Compare distinct IDs and totals by currency with the source. Supply the other snapshot, control and policy to [Weekly Close](https://github.com/ai-gtm-co/weekly-close). Resolve duplicate IDs in the source before conversion. To keep the original export unchanged, always write to a new file.

### File boundaries

- CSV, tab, pipe and semicolon exports, UTF-8 or BOM-marked UTF-16. Override with `--encoding cp1252` or `--encoding latin-1`, `--delimiter tab` or a quoted separator. `--header-row` counts from one. Remove report footers, grouped subtotals and blank header cells.
- XLSX reads one visible sheet by number. All rows on the sheet count, including filtered rows. Supply flat values, unmerged cells and IDs stored as text. Formulas, errors and potentially rounded long numbers stop the read. Save older binary workbooks as a details-only XLSX or UTF-8 CSV.
- JSON arrays, one object per line and single `records`, `results`, `data`, `items` or `value` envelopes. Nested properties use dotted paths. Reconcile pagination and flatten one-to-many associations to separate tables first.
- Up to 32 MiB per file, 200,000 data rows, 512 columns and three million cells. Keep each review population intact. The receiving skill may have smaller limits. CSV output rejects formula-like cells and control characters. Import IDs as text in your spreadsheet.

## Carry work into the next review

Run this short example to see a duplicate group open, clear and reopen on a later revision.

~~~sh
python -I -B -S ops.py review data-quality --demo input --book ../practice-book
python -I -B -S ops.py review data-quality --demo repaired --book ../practice-book
python -I -B -S ops.py review data-quality --demo input --book ../practice-book
python -I -B -S ops.py history ../practice-book
~~~

For real data, prepare [the skill tables and column map](projection.md) and an independently checked membership register. Use a separate book per team, scope, skill and currency. Keep one writer per book.

~~~sh
python -I -B -S ops.py review data-quality --tables ../accounts --register ../roster.json --assign ../assign.csv --book ../quality-book
~~~

The tables folder needs normalized CSVs and `columns.json`. Run `python -I -B -S workflows/exports.py --skill gtm-data-quality --templates ../practice-accounts` to see the structure. Replace every practice row, parameter and scope value before use. Source the register independently. A prepared skill JSON packet also works with `--input`. The optional assignment CSV has `id,owner,due` in order, one open record per row and ISO dates. Otherwise new issues use the skill's responsible role and a one-calendar-day target. Change it with `--due-days`. Open items keep their original owner and deadline until explicitly reassigned.

Each numbered revision holds `queue.csv`, `review.json` and a digest. The CSV puts earlier deadlines first. The JSON records added and removed reasons. Fewer outstanding reasons means `IMPROVED`. A checked, present record without issues becomes `CLEARED`. If flagged again it becomes `REOPENED`. An absent record stays open as `MISSING`. An unverified population cannot advance the book. Store the latest digest independently if you need to detect replacement or deletion of history. Local checksums cannot prove who supplied the evidence.

## Carry one decision across tools

Install [the connected tools](routes.md) once. This example starts with fictional inputs. The same reference, snapshot, reason, owner and deadline must agree across the queue, decision and approval evidence.

~~~sh
python -I -B -S connect.py init inbound ../inbound
python -I -B -S ops.py evidence inbound ../inbound --out ../inbound.json
python -I -B -S ops.py carry ../inbound --manifest ../inbound.json --at 2026-12-01T15:01:00Z --slots 1 --out ../correction
python -I -B -S ops.py evidence correction ../correction --out ../correction.json
python -I -B -S ops.py evidence correction ../correction --verify ../correction.json
~~~

`evidence` works on all six routes. It binds each tool result to an inventory of the packet. Store the manifest outside that directory. `carry` replays the inbound checks, copies only the matching decision files and runs the correction review through triage, approval and delivery recovery. The hold in the example is expected. Other routes can share a manifest for replay without assuming their records join. A saved decision grants no permission to act.

## Would another ranking have picked better opportunities?

Freeze each candidate list before the outcome window starts. Score every eligible ID under both policies at the same instant. Define the outcome in advance, such as a held meeting within 30 days. Join the independently observed labels afterward.

~~~sh
python -I -B -S ops.py evaluate examples/ops/ranking.csv examples/ops/outcomes.csv --as-of 2026-11-30T00:00:00Z --days 30 --capacity 2 --out ../picks.json
~~~

In the [two scoring windows](../examples/ops/ranking.csv) both policies have four slots altogether and share three picks. The agent selects D-02 where the baseline selects D-03. With the [recorded outcomes](../examples/ops/outcomes.csv) the agent captures three positives and the baseline two. Open `picks.json` to inspect each selection.

Use probabilities between zero and one and timestamps with offsets. `observed_at` is when the full-horizon label was confirmed, even for an early win. Missing or later labels remain unknown. The range shows the best and worst possible difference in hits. Unknown outcomes on shared picks cancel. Brier scores measure probability error on known labels, lower is better. A split tie uses ascending ID for reproducibility and triggers a hold. Immature windows also trigger a hold. If you only collect outcomes for people who received outreach, selection bias can dominate. Use a controlled experiment to estimate the effect of acting.

## Read an approved source

Stay with files unless a data owner has approved the exact source and columns. Start with a local table.

~~~sh
python -I -B -S ops.py source sqlite --database ../snapshot.db --table opportunities --fields id,stage,amount,currency,close_date --out ../snapshot.csv
~~~

For a network read, a human must independently verify the host and scope. Set up short-lived, read-only access outside the tool. Keep credentials out of arguments, maps and chat. Use a dedicated process with only the access needed. `--live` is required for every network source. The HTTPS modes use `REVENUE_READ_TOKEN` and a hostname without a scheme. They accept no arbitrary URL or query text.

| `source` mode | What to supply |
| --- | --- |
| `objects` | `--host HOST --table deals --fields id,dealstage,amount,closedate,deal_currency_code` for a v3 object collection with property bags and an `after` cursor. |
| `query` | `--host HOST --version 60.0 --table Opportunity --fields Id,StageName,Amount,CurrencyIsoCode,CloseDate` for a versioned query endpoint. Select a supported version. |
| `odata` | `--host HOST --table opportunities --fields opportunityid,estimatedvalue,estimatedclosedate` for a v9.2 entity set. Request your approved currency and stage keys separately when needed. |
| `messages` | `--host HOST --fields id,conversationId,receivedDateTime` for message metadata from `/v1.0/me/messages`. Body, subject, recipients and attachments are excluded. |
| `warehouse` | `--client PATH --table reporting.open_deals --fields id,stage,amount` with an approved local `psql` binary and a read-only `PGSERVICE`. The query runs in a read-only transaction. |

Append `--live --out ../selected.csv` to the chosen command after approval. Use a scoped view or account. The adapters have no row filters. The default 10,000-row cap stops an oversized read without saving a partial table. The HTTPS adapters refuse redirects, changed origins and repeated cursors. A successful read still needs independent reconciliation. The HTTPS modes have local fixture coverage. The warehouse example requires your own approved client. Confirm the version and permissions in your own environment before operational use.

`REVIEW` exits 0. `INVALID` exits 2. `HOLD` exits 3. `UNVERIFIED` exits 4. No state authorizes a message, account change or external action.

## Review the stages in each pipeline

Keep the raw export intact. Run the two commands below from Revenue Skills, pausing between them to review the private plan.

~~~sh
python -I -B -S ops.py inspect ../deals.csv --target pipeline-review --plan ../deals-map.json
python -I -B -S ops.py triage ../deals.csv --plan ../deals-map.json --as-of 2026-12-20 --out ../exceptions.csv
~~~

In the saved plan, review each label under `lifecycle.pipelines`. Choose open, won, lost or closed. Use closed only when the outcome is unknown. Leave a null label for review. The empty pipeline key covers a file without a pipeline column. Keep a separate plan for each CRM view. Row counts describe the inspected file. In a seller workspace the same settings live in the deal file's plan.

A single false win flag cannot establish an open deal. Both outcome flags, the closed flag and any mapped status must agree. A new pipeline, a conflicting flag or an unknown stage without enough evidence belongs in the repair queue. CRM flags do not determine which stages finance includes in a reporting definition. For the standalone pipeline bridge, review its own stage map. That skill requires an explicit win or loss for a closed deal and checks exported flags before comparing cuts.

## Confirm the format once

For an opportunities report, choose the detail rows with the opportunity ID, owner, stage, amount, currency, close date and the closed and won flags. For a deal view, include Record ID, Deal owner, Deal stage, Amount, Deal currency, Close date, Pipeline and the separate closed-won and closed-lost properties when available. Keep the original IDs as text. Use the inspection command above before changing anything in a spreadsheet.

A column containing 12/19/2026 can establish month-first dates. A column of 10/11/2026 alone cannot. The inspector suggests a common format only if all nonblank values agree. Check the plan before passing it to triage. An amount such as 12,500.00 uses major units with grouped thousands. Currency scale still needs separate confirmation. Revisit the plan if the export settings change.

The reader recognizes a final two-field Grand Total line on a deal report or a full-width total with only its amount populated. Review the excluded footer in the original file. A total is never evidence of a missing deal's identity. Other widths, mid-file footers, conflicting dates and malformed money require repair. Named tool packets retain their strict CSV reader.

## See what was left out

~~~sh
python -I -B -S ops.py triage examples/ops/open-deals.csv --as-of 2026-12-01 --scope north --control examples/ops/report-counts.json --out ../repair.csv
~~~

Five rows match the separate report totals. Only two have an owner and a unique ID. Both copies of the duplicated deal are excluded. Their raw row amounts remain visible in the excluded group, so never treat that group as distinct pipeline. A missing amount contributes to the unknown count. Review the original record number to correct the source. An overdue deal can still be a valid open record.

Supply your own count, currencies and page coverage from the same separately observed reporting scope and date. Use plain major-unit decimal strings. Record the control origin accurately. An ID list copied from the export cannot prove completeness. An independent report can corroborate totals while missing a wrong site assignment. Keep private identifiers out of support reports.

The completed preview exits 3 when exceptions need attention. A control mismatch exits 4. With `--strict`, include the independently supplied `deal_ids` array in the control. Both the ID roster and the report totals must match, with zero excluded rows. Use [export receipts](intake.md) to check freshness before comparing cuts. A report never authorizes a signed close or CRM change. If coverage is unavailable, review exceptions locally and obtain the missing evidence.

[Compare a review with the current process](field-review.md) using a private, blinded sample.
