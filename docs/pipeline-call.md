# Prepare a pipeline call from one export

[Operations](operations.md) · [File boundaries](operations.md#file-boundaries) · [Storage and access](../SECURITY.md)

Run this from the repository root with Python 3.12 or newer. Use the reporting date of the export. The command prints aggregate JSON. Add `--out` to save evidence in a new private JSON file outside repositories, shared folders and synced storage.

~~~sh
python -I -B -S ops.py pipeline examples/call-review/opportunities.csv --as-of 2027-01-15 --out ../call.json
~~~

The [fictional export](../examples/call-review/opportunities.csv) has nine rows and eight distinct IDs. The command finishes with `HOLD` (exit 3) and saves the file. Four unique open opportunities have usable close dates. Three are overdue. Start the meeting with these questions.

| Logical row | Evidence | Internal review |
| --- | --- | --- |
| 2 · F-101 | Close Jan 6, next step due Jan 4 | Ask Desk-East what happened to the scheduled step and what supports a revised date. |
| 4 · F-103 | Close Jan 12, unassigned | Operations checks the owner before preparing any handoff. |
| 5 · F-104 | Close Jan 13, missing currency, contact restricted | Keep the restriction in place. Review timing internally and recover currency evidence separately. |

The overdue amounts supported by the file are **215075 EUR minor units** and **80025 USD minor units**. One overdue row lacks a price in known units. The two conflicting F-105 rows stay out of both totals. F-106 is closed. F-107 needs a stage decision. F-108 lacks a close date but still contributes to the open GBP subtotal.

## Prepare a private list for one owner

~~~sh
python -I -B -S ops.py pipeline examples/call-review/opportunities.csv --as-of 2027-01-15 --owner Desk-East --out ../east.json
~~~

This saves questions for rows 2 and 5. Match the owner exactly, including case. The command checks for duplicates and inconsistent owner labels across the entire input before filtering. It excludes unresolved ownership, duplicate IDs, closed deals and unresolved stages. A missing or unusable owner match stops the command. A valid owner with no questions receives an empty list.

Keep the combined report with operations. The owner file omits amounts, free-text notes, raw flags, other owners, combined totals and file digests. It keeps the relevant row numbers, IDs, dates and restriction status. Verify the recipient's identity and access separately. A display label can refer to more than one person. Shell history may retain the owner argument.

## Review an unfamiliar export

Use the original opportunity report, including its contact restrictions and outcome flags. Keep one row per opportunity. Inspect aliases and local formats before relying on them.

~~~sh
python -I -B -S ops.py inspect ../deals.csv --target pipeline-review --plan ../call-map.json
python -I -B -S ops.py pipeline ../deals.csv --as-of 2027-01-15 --plan ../call-map.json --out ../reviewed.json
~~~

Between commands, open the private plan. Confirm the exact source columns, dates, stage definitions, units and alternative matches. Keep absent sources null. Reordered columns are accepted. A different header set, delimiter or sheet layout requires another inspection. Recheck meaning and scale even if the headers stay the same.

- **Identity and stage.** Use unmodified IDs and owners. Check that ownership refers to the opportunity. Familiar headers include `Opportunity Owner ID`, `hubspot_owner_id`, `StageName`, `Deal stage` and `properties.hs_object_id`. For custom labels edit `fields`. Resolve stage labels per pipeline in `lifecycle.pipelines`. For numeric stage codes use an explicit `stage` lookup and verify the translated labels. Conflicting CRM outcomes remain unresolved.
- **Calendar.** Without a plan the call checks ISO dates such as `2027-01-15`. Review local dates and timestamps explicitly. For example, choose `mdy` or `dmy` for slash dates, `dmy-dot` for `31.12.2026`, `dmy-dash` or `mdy-dash` for day or month first, and `ymd-slash` for `2026/12/31`. A reviewed `iso-calendar` uses the day as written. Resolve time zone or reporting-calendar differences upstream. A date equal to the cut is due today.
- **Next step.** The optional `call_fields` section maps `next_step` text and `next_step_date` separately. A blank mapped field is missing. An absent column leaves that check unavailable. Only a scheduled date before the cut supports `stale_next_step`. Check whether the step already happened. Neither a blank step nor an old activity proves silence.
- **Money.** Use `integer` for stored minor units. Ordinary `Amount` suggests `major-2`. Confirm two-decimal units before relying on subtotals. Reviewed formats include `major-2-grouped` for `1,234.50`, `major-2-comma` for `1.234,50`, and `major-2-space` for `1 234.50`. See [mapping formats](operations.md#read-the-plan-once-reuse-it-on-the-next-cut) for zero and three decimal places. Currency codes receive syntax and common scale checks. Verify actual codes independently. Only currency can be constant, and only with separate evidence of a single report currency. Otherwise re-export with currency.
- **Contact restrictions.** Recognized flags include Do Not Contact, Do Not Call, Email Opt Out and Contact Permission. A restriction wins over a conflicting positive flag. Missing or unreadable evidence is unknown. Review custom columns and related contact records separately. No result permits outreach, assignment, a CRM edit or any other action.

## Read coverage before counting

The full `pipeline-call/1` file keeps the source and optional plan digests, selected fields and a flat `records` array. Each logical data row retains `row`, `id`, `owner`, stable `issues` codes and the checks it qualified for. Logical row numbers count from the selected header, usually with the first record at 2. They can differ from physical lines or sheet positions. Recognized trailing grand totals are disclosed separately. Follow `repair_queue` row numbers and action keys into `records` and `repair_actions`. The separate `pipeline-owner/1` file is a filtered question list.

For each check, `coverage` gives requirements and eligible and excluded counts across all input rows. Zero eligible rows means the check supplied no result. Missing owner does not suppress the date check. Missing currency or amount suppresses that row's financial contribution. `open_minor` groups priced, unique open rows by currency. `overdue_minor` narrows those subtotals to overdue rows. Use `overdue_unpriced_rows` to see what the latter omits. Empty maps supply no amount. There is no exchange conversion or forecast.

`REVIEW` (exit 0) and `HOLD` (exit 3) both describe completed reviews. `INVALID` (exit 2) requires correction. Population stays `UNVERIFIED` and authority stays `none`. Verify source scope, pages, independent IDs and currency totals before relying on the cut. See [intake](intake.md) for separate controls. Keep the original export and reviewed plan privately for replay.
