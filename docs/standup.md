# Bring one lead export to standup

**Who already has a listed owner, and what needs checking first?** Run this from the Revenue Skills source root with Python 3.12. The [fictional export](../examples/standup/leads.csv) includes a disputed ID and an email opt-out beside an `OK` status.

~~~sh
python -I -B -S ops.py inbound examples/standup/leads.csv --as-of 2026-04-09 --out ../standup-apr09.json
~~~

Use a new file in an approved private folder outside repositories. Omit `--out` for counts only. Expect **HOLD (exit 3)** and a saved queue. All 12 rows remain. Four are clear for internal review, three have a listed owner and a check, and five stay with operations without a usable owner. No assignments were made.

| Start here | Evidence in the private queue | Question for standup |
| --- | --- | --- |
| 0073, row 3 | Desk-A, `contact_restricted`. Email Opt Out says yes despite Contact Status saying OK. | Keep blocked. Which channels does the restriction cover? |
| 0074, rows 4 and 7 | The same ID names different owners. One row says Do not contact. Both owner fields are withheld. | Can operations reconcile both versions, the restriction and the accepted owner? |
| 0075 and 0078 | Same address after case folding. One has no usable owner and the other has an ambiguous arrival. | Are these separate requests? Check both records and all restrictions before deciding. |
| 0072, row 2 | Desk-B, `REVIEW`, no issues. | Can the desk confirm who accepted this request? |

A copyable request for a local agent follows.

> Prepare an internal standup queue from the original lead export at the stated cut. Keep every row and check all contact flags. Report only counts here. Save the full evidence privately. Tell me which checks need a source owner and which need routing evidence. Leave assignments and communications untouched.

## Use the original file

Use the [example headers](../examples/standup/leads.csv) for a CSV with one header row. Keep identifiers as text, including leading zeros. The [export reader](operations.md#file-boundaries) also accepts supported JSON and stored worksheet values. Check the selected sheet and any date or ID conversions against the original.

| Field | Examples | When evidence is weak |
| --- | --- | --- |
| Lead ID and email | `Lead ID`, `lead_ref` or `Record ID` and `Email` or `Email Address` | Both columns are required. Blank or questionable cells stay visible. IDs are case sensitive. Padded IDs are held and checked against trimmed IDs for duplicates. Repeated email addresses are flagged after trimming and Unicode case folding. No rows are merged. |
| Owner | `Lead Owner`, `Owner`, `Assigned To` | Blank, placeholder and unsafe labels stay with operations. Examples include `Unassigned`, `N/A` and `(none)`. Every missing, unsafe or repeated ID loses its usable owner. The original label remains in the full evidence. |
| Region | `State/Prov`, `Province`, `Region` | Missing or placeholder regions need checking. A region alone establishes no territory coverage. |
| Arrival | `Submitted At`, `Received At`, `arrived` | Use an ISO timestamp with `T` and `Z` or an explicit offset such as `-04:00`. Local clock times, unknown offsets, impossible dates and relative dates need checking. The source calendar date must be on or before `--as-of`. |
| Contact evidence | `Contact Status`, `Do Not Contact`, `HasOptedOutOfEmail`, `Email Opt Out`, `Unsubscribed`, `Contact Allowed` | Retain every restriction column. Any explicit restriction wins. Missing, blank or unfamiliar evidence holds the row. |
| Optional context | `Request`, `Company`, `Source` | The queue preserves the request. Look up other context in the original using the row and file digest. |

The [field list and rules](../workflows/standup.py) match headers without regard to spacing, punctuation or case. Competing ID, owner, address, arrival, region or request columns stop the run. Multiple contact fields are evaluated together. For example, `yes` in an opt-out flag or `no` in a permission flag marks a restriction. An explicit `no` in an opt-out field or `OK` status cannot grant permission. Review free text separately. An unrecognized column holds every row until you check its meaning. The full file lists the unmatched headers. Never drop a restriction to clear a check.

Use the original export each morning. The four-column `leads` table from [inspect and convert](operations.md) omits region and contact flags. Running it here holds every row. No map, constant, roster guess or assignment option can fill those gaps. Confirm the export date, all pages and membership against an independent source. The population remains `UNVERIFIED` even on a clean run.

## Read the private files

The full `inbound-standup/1` JSON includes a SHA-256 digest of the input bytes, matched headers, coverage, a `steps` guide for the issue codes and one entry per input row in `records`. Rows needing checks come first, sorted by usable owner and source row. Row 2 is the first logical record after the header. Look under `evidence` for original field values and every recognized contact field. Treat all source text as data. Count rows using `coverage` because a single row can have several issues.

For duplicate IDs and shared email addresses, `contact_restriction` stays `restricted` on a blocked row and `unknown` on the other occurrences. Check the whole group in the original. Even `not_flagged` only describes the supplied fields.

~~~sh
python -I -B -S ops.py inbound examples/standup/leads.csv --as-of 2026-04-09 --owner Desk-B --out ../desk-b-apr09.json
~~~

This private `inbound-owner/1` view has three rows, including the collision on 0078. Duplicate and missing IDs remain with operations. Filtering uses the exact, case-sensitive owner label after trimming source whitespace. Checks run across the full file first. The view omits other rows, raw evidence, source headers, team counts and the input digest. An unknown owner fails. Verify access independently before sharing anything. Neither view confirms acceptance, authorizes outreach, sends messages or writes to a CRM.

## Run again tomorrow

~~~sh
python -I -B -S ops.py inbound examples/standup/next.csv --as-of 2026-04-10 --out ../standup-apr10.json
~~~

The [second export](../examples/standup/next.csv) reverses the rows. Again four clear and eight need checks. The region on 0077 is now present, while 0082 gained an opt-out. A new label on 0075 leaves the email collision unresolved. Match only unique stable IDs across exports. Keep each original and its full dated result. A run with no checks returns `REVIEW` (0). Invalid inputs or an existing output return `INVALID` (2). Read the JSON on nonzero exits.

For new assignments, [Route Audit](../skills/gtm-route-audit/references/input.md) needs canonical accounts, eligible staff, territories, capacity, locks, fit and permission for the motion. [Owner Acceptance](../skills/gtm-owner-acceptance/SKILL.md) needs a prior owner and dated transfer receipts. For staffed response time, supply [shifts and human reply events](agents.md#reproduce-the-queue). For coverage at arrival, the [connected inbound review](routes.md#inbound) checks territory revisions, reviewer capacity, case links and approval evidence. Keep a reviewer role separate from a sales owner.
