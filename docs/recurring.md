# Repeat a pipeline call or inbound standup

Use one private book per report scope. Each run checks a new raw export with the existing [pipeline](pipeline-call.md) or [inbound](standup.md) engine. It also tracks which issues persisted, cleared or returned. A change of owner label gets a separate entry even when the issues stayed the same.

**Exploratory only.** Population remains `UNVERIFIED` and authority remains `none`. No signoff, assignment, contact, scheduling or live connection. Verify the export job, reporting calendar, pages, scope, restrictions and membership independently. See [intake](intake.md) for separate controls.

## Try three pipeline cuts

Run each command separately from the source root with Python 3.12 or newer. Use a private, unsynced parent directory outside repositories. Replace the example sibling paths if necessary. Start with a new plan filename and a new book directory. All rows are fictional.

~~~sh
python -I -B -S ops.py inspect examples/call-review/opportunities.csv --target pipeline-review --plan ../map.json
~~~

Review the [mapping](operations.md#read-the-plan-once-reuse-it-on-the-next-cut) before continuing. In this example the amount is in two-decimal major units. Preserve all restriction columns. Each of the next three commands saves a completed review and returns `HOLD` (exit 3).

~~~sh
python -I -B -S ops.py recurring examples/call-review/opportunities.csv --config examples/recurring/pipeline.json --plan ../map.json --as-of 2027-01-15 --exported-on 2027-01-15 --book ../calls
python -I -B -S ops.py recurring examples/recurring/jan16.csv --config examples/recurring/pipeline.json --plan ../map.json --as-of 2027-01-16 --exported-on 2027-01-16 --book ../calls
python -I -B -S ops.py recurring examples/recurring/jan17.csv --config examples/recurring/pipeline.json --plan ../map.json --as-of 2027-01-17 --exported-on 2027-01-17 --book ../calls
~~~

| Cut | New | Persistent | Resolved | Reopened | Deferred | Transfers |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Jan 15 | 10 | 0 | 0 | 0 | 0 | 0 |
| Jan 16 | 1 | 7 | 2 | 0 | 1 | 1 |
| Jan 17 | 1 | 8 | 0 | 1 | 1 | 0 |

On Jan 16, F-101 moves from Desk-East to Desk-West. Its overdue close clears while its stale step persists. On Jan 17, the close is overdue again. F-104 remains blocked despite a later negative flag. Both F-105 rows stay in the engine report and outside the issue comparison.

## Try two inbound cuts

~~~sh
python -I -B -S ops.py recurring examples/standup/leads.csv --config examples/recurring/inbound.json --as-of 2026-04-09 --exported-on 2026-04-09 --book ../standups
python -I -B -S ops.py recurring examples/standup/next.csv --config examples/recurring/inbound.json --as-of 2026-04-10 --exported-on 2026-04-10 --book ../standups
~~~

Both runs return `HOLD`. The second has one new restriction on 0082, six persistent issues and two resolved issues. Region returns on 0077 and 0075 gains a label. A previously missing owner cannot establish a transfer. The repeated 0074 and the blank ID account for three unmatched rows. Always use the original export. The converted leads table omits contact evidence.

## Set up your own book

1. Copy the [pipeline configuration](../examples/recurring/pipeline.json) or [inbound configuration](../examples/recurring/inbound.json) into private storage. Choose a stable `scope` for one report population. Set a positive integer `version` and inclusive `valid_from` and `valid_through` dates. Keep the schema and workflow keys.
2. In a private terminal, use `ops.py inspect FILE --headers` to obtain the ordered `headers` and `layout`. For pipeline, add `--target pipeline-review` and the same reader options as the reviewed map. Copy both values exactly into the configuration. Renamed, added or missing headers and changed layouts stop the run. A different column order also stops by default. If you confirm that values moved with their exact headers, rerun with `--confirm-reorder`. The book records that choice and checks for repeated rows in the original column order.
3. Supply the configuration and an original export for each cut. Pipeline accepts the same optional `--plan` on every run. Omitting it throughout uses native detection. Inbound always uses its native fields and requires no map. A new plan, workflow, scope or schema needs a separate book and manual reconciliation of earlier holds. For a date renewal, increase the config version and start its validity after the last recorded cut. Preserve the original bytes of each version.
4. Set `--exported-on` from the source snapshot and `--as-of` from the reporting calendar. The dates must match. A later cut must advance both. These are supplied dates. They cannot prove capture time. Reusing any prior export or its parsed rows in a different order stops the run, even for genuinely unchanged data. A changed cell can evade replay detection. Investigate the original job before relying on freshness.

## Verify and read the evidence

~~~sh
python -I -B -S ops.py recurring --verify --book ../calls
python -I -B -S ops.py recurring --verify --book ../calls --owner Desk-East --out ../east.json
~~~

The first command checks every revision and prints the latest aggregate summary. The second prints only the selected owner's summary and writes current IDs, current issue codes and conservative contact status to a new private file. F-104 is the only eligible Desk-East row in this example. Use an exact current owner label. Only unique usable IDs with unambiguous owner labels qualify. Pipeline also requires an open deal eligible for owner review. Former owners, transfers, prior issues, raw flags, emails, amounts and team counts stay out of this file. Verify recipient access separately. Shell history may retain the label.

Keep the whole book with operations. Each numbered directory contains the original engine output in `report.json`, the supplied `config.json`, optional `plan.json`, a `review.json` with changes and hashes, and its SHA-256 in `digest.txt`. Retain raw exports separately. The book stores their hashes. Use the engine report for current row evidence and the recurring review for historical holds.

- Each change is an exact, case-sensitive ID and issue-code pair. New pairs enter `active`. Persistent pairs were already active. Resolved pairs enter `closed`. Reopened pairs had previously resolved. These terms describe recorded checks. A resolved code alone cannot prove a repair.
- Deferred pairs remain active. A missing, padded, invalid or repeated ID cannot clear earlier work. Previously matched IDs stay in `absent_ids` until uniquely observed again. Unavailable overdue or staleness checks cannot clear earlier findings. Transfers require usable labels on both consecutive cuts and establish no owner acceptance.
- A known restriction stays blocked in this book, including one on a disputed occurrence with the same trimmed ID. Check `retained_blocks` even if `active` is empty. Rows with unknown restriction status count toward `unknown_restrictions` and hold the review. Never infer permission from a missing flag, a different ID or a new book. Investigate unidentifiable rows and related contacts separately.

An identical retry of the latest cut returns its saved summary without writing. Conflicting same-day inputs, older cuts, damaged files and invalid configurations return `INVALID` (2). A completed `REVIEW` (0) or `HOLD` (3) is published locally by renaming a complete revision into place. Use one writer at a time. Keep backups and the latest digest separately. The local chain cannot detect removal of the entire tail or a complete rewrite by someone who can change the book. Recover original files before retrying. The [reader and output limits](operations.md#file-boundaries) apply to each file, including accumulated history.
