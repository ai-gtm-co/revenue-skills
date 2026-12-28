# What did each confirmed attendee cost?

From the Revenue Skills source root, run [the command](../attendance.py) offline with Python 3.12 and its standard library. Choose five CSV exports or [one JSON ledger](#replay-the-fictional-ledger). No installation, account or other repository is needed. Keep inputs, aggregates and any `--private` evidence in [private storage](../SECURITY.md). Even a small aggregate can reveal personal information.

## Run five CSV exports

~~~sh
python -I -B -S attendance.py --csv-dir examples/attendance-csv
python -I -B -S attendance.py --csv-dir "PRIVATE/event exports" --json
~~~

The first command runs a [fictional example](../examples/attendance-csv) and exits 0. Three January scans represent two people. February has no activity. March adds USD 10.01 with no events. Divide USD 1,250.01 by two and round once to get **USD 625.01 per attendee**. In the second command, replace the path with your approved folder. No JSON conversion is needed.

Save all five files as comma-separated UTF-8 with or without a BOM. Use the exact headers in any order. Each file can contain up to 4 MiB and 5,000 data rows. Row 1 in a diagnostic means the first record after the header. Keep the headers in empty tables. Supply at least one ledger month.

| File | Headers | What to check |
| --- | --- | --- |
| `Spend.csv` or `Ledger.csv` | `Month,GL code,Line memo,Net USD` | Include every `YYYY-MM`, even if a zero line is needed. Supply a GL code for each line. |
| `Events.csv` or `Sessions.csv` | `Session,Title,Starts UTC,Ends UTC` | Supply one row per session and cover its start month in the ledger. |
| `Bookings.csv` | `Booking,Session,CRM Contact,Cancelled UTC` | Link each booking to a session. Leave the cancellation blank if none occurred. |
| `Reviewed contacts.csv` | `CRM Contact,Person,Roster Ref` | Give each contact one reviewed mapping. Multiple contacts can map to the same person. |
| `Entry.csv` | `Entry ID,Booking,First Scan UTC` | Link each first scan to one booking during its session. |

Choose one filename per row. If both names for a table are present, the import stops so you can identify the correct export.

Use plain USD amounts such as `1234.56` or quote thousands as `"1,234.56"`. Use at most two decimal places and a maximum of 10¹² cents per charge or credit. Credits can be negative. The importer sums integer cents across all GL lines per month. A monthly net must be between zero and 10¹² cents. Repeating the same month, GL code, memo and amount stops the import. Ask finance to distinguish genuine separate charges in the memo.

Use the [ID and UTC formats below](#prepare-one-local-ledger). A blank or unmapped booking contact, or a reviewed contact with both identity fields blank, leaves identity pending for eligible bookings. A partial mapping is invalid. The importer never guesses from a contact ID or title. Add `--private --json` to identify affected bookings. Titles, memos and CRM contact keys stay out of the report.

## Which bookings are holding up the report?

Run each complete export separately. A replacement covers the same period, so appending it would double-count spend. If the summary says HOLD, run this in an approved private workspace.

~~~sh
python -I -B -S attendance.py --csv-dir "PRIVATE/event exports" --private --exceptions
~~~

The summary still covers every booking. The list below it shows only the bookings that block costs. Add `--json` for an `exceptions` array. Each `registration_row` points into Bookings.csv and each `checkin_row` into Entry.csv. Count data records from one, skipping headers. A missing scan has no row number. With JSON input, use the same numbering in `registrations` and `checkins`.

For `IDENTITY_PENDING`, follow the booking’s CRM Contact to Reviewed contacts.csv and check other bookings using that key. A missing mapping can affect unchanged bookings. For `CANCELLATION_CONFLICT`, reconcile the cancellation and scan times with the event owner. Review every flagged row even when the attendee count stays the same. Omit `--exceptions` to inspect the full private trace.

## Replay the fictional ledger

**USD 230.00 across both months.** One person checked in. April had no events, but its USD 42.50 still belongs in the spend total. Ask the event owner to confirm the empty calendar and finance to reconcile the charge before using that figure.

~~~sh
python -I -B -S attendance.py --demo
python -I -B -S attendance.py --input examples/attendance.json --private --json
python -I -B -S checks/check_attendance.py
~~~

All three commands exit 0. The first two read [the same fictional input](../examples/attendance.json). The first prints a short brief. The second exposes the registration decisions in `trace`. The [checks](../checks/check_attendance.py) also run changed inputs in temporary storage.

| UTC period | Spend | Events | Valid registrations | Unique registrants | Confirmed attendees | Cost per attendee |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| March 2026 | $187.50 | 1 | 2 of 3 | 1 | 1 | $187.50 |
| April 2026 | $42.50 | 0 | 0 of 0 | 0 | 0 | Undefined |
| Both months | $230.00 | 1 | 2 of 3 | 1 | 1 | $230.00 |

Follow the three registrations in the detailed result.

- `Seat21` and `Seat29` are separate bookings. The roster entry `Roster8` confirms the same person, `Mint`, for both. Only `Seat29` has an in-session check-in, `Scan67`. Count Mint once.
- `Seat54` belongs to Ochre. The cancellation arrived exactly at the 16:00 UTC start, so exclude this registration.
- Check the math in cents. Add 18,750 and 4,250, then divide by one distinct attendee. April alone has no denominator. Reporting a zero cost there would imply a measured cost.

**Try removing the scan.** In a separate copy outside the repository, replace the entire `checkins` array with `[]`. Pass the copy to `--input` with `--json`. Expect REVIEW, two valid registrations, one unique registrant, zero confirmed attendees and `total.cost_per_attendee_minor` equal to `null`. Cost per registrant stays at 23,000 cents. Check scan coverage before concluding nobody came. Restore the scan to recover the original answer.

## Prepare one local ledger

Use `python -I -B -S attendance.py --input "PRIVATE/ledger.json" --json` with an approved JSON file. Both input modes omit individual IDs unless you add `--private`.

Use the example's exact keys, `schema` of `campaign-attendance/1` and `currency` of `USD`. Supply one campaign or other single agreed scope. The UTF-8 JSON file can contain up to 4 MiB and 5,000 rows per array. Each table needs distinct, stable, case-sensitive IDs of 1–64 ASCII letters, digits, dots, underscores or hyphens, starting with a letter or digit. Use opaque IDs for people and evidence. All timestamps use whole UTC seconds in `YYYY-MM-DDTHH:MM:SSZ` form.

| Array | What each row means |
| --- | --- |
| `periods` | A calendar month identified by `id` in `YYYY-MM` format. Supply one or more consecutive months, including empty months. `spend_minor` is that month's ledger total in integer USD cents from 0 through 10¹². |
| `events` | One session with an `id`, `start` and later `end`. Assign the entire event to the month of its start, including sessions that cross midnight. A month includes its first midnight UTC and excludes the next month's first midnight. |
| `registrations` | One source booking `id` linked to an `event`. Supply a stable `person` and an `identity_ref` pointing to the steward's reviewed person mapping. A reference can support multiple bookings for the same person. Use two nulls for unresolved identity. Never infer a match from names or shared accounts. |
| `checkins` | One confirmed entry record with its source `id`, linked `registration` and observed `at` time. Supply only the first confirmed entry per booking. It must fall at or after event start and strictly before event end. An invitation or RSVP cannot serve as a scan. |

Use `cancelled_at: null` for no cancellation. Cancellation at or before event start excludes that booking. A later cancellation leaves the booking eligible and increments `late_cancellations`. A scan against an excluded booking signals a conflict. The tool counts eligible rows in `valid_registrations` even when identity is pending. Only confirmed people enter the unique counts. Multiple eligible bookings and multiple confirmed visits by one person count once per month and once across the full ledger.

For each cost, divide spend by the corresponding distinct people in that scope. Round once to the nearest cent, with exact half cents rounded up. Recompute the total from all spend and the union of people. Summing monthly people or averaging monthly costs can give the wrong answer.

## Act on the result

| Exit | Decision |
| --- | --- |
| 0 · REVIEW | Check the calendar, roster, scan log and spend against independent records. A zero denominator produces `null` for that cost. A positive denominator with no spend gives zero. |
| 3 · HOLD | Ask the steward to resolve an eligible booking with unknown identity or a scan for a cancelled booking. Use `--private --json` to find `IDENTITY_PENDING` or `CANCELLATION_CONFLICT`. Counts describe the available evidence. Both costs are withheld as `null` for affected months and the overall total. Correct the evidence and replay. |
| 2 · INVALID | Repair the source and rerun the full input. Missing files, duplicate IDs, repeated JSON keys, conflicting identity references, broken session or booking links, extra fields, invalid times and gaps in the ledger stop the review without totals. A repeated source ID fails even when both rows agree. |

The result covers only supplied records. It cannot authenticate a roster or scan, detect every omitted event or boundary month, or verify a spend allocation. Keep [opportunity credit and applied payments](../skills/gtm-campaign-attribution/references/attribution.md) separate. This review cannot estimate incremental sales or return, authorize a spend change or write to a CRM.
