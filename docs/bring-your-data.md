# Bring your own data

Have one export? [Inspect its columns, map fields or build a pipeline worklist](operations.md).

[Overview](../README.md) · [Operator guide](operator-guide.md) · [Workflow contract](../workflow.json) · [Decision schema](decision.schema.json)

**Data steward** · Reconcile account quality with a separately prepared population and report distinct exposure.

The account schema carries a permission value so a steward can inspect the original preference while resolving identity. The quality check validates that field without scoring it. A denial or unknown preference still applies after a repair. Never use this result to authorize outreach.

[Map the files](#input-map) · [Read the decision](#what-to-take-to-the-meeting) · [Run the supplied case](#reproduce-the-supplied-decision)

## Set up a separate folder

Use Python 3.12 from the root of a complete copy. The commands use the standard library. No service or package installation is required.

Run both lines once unchanged to practice. The first creates a new sibling folder containing fictional inputs. The second reads that folder and returns the same decision in supplied mode. A copied example is still fictional.

~~~sh
python -I -B -S handoff.py --init ../revenue-skills-input
python -I -B -S handoff.py --folder ../revenue-skills-input
~~~

Work in an approved private location. Keep originals read-only. Collect one complete, authorized cut and replace the examples together. Use opaque IDs wherever the contract permits. Keep credentials and unrelated records out.

## Input map

| File relative to the new folder | Example in this project |
| --- | --- |
| `tables/accounts.csv` | [examples/handoff/tables/accounts.csv](../examples/handoff/tables/accounts.csv) |
| `tables/columns.json` | [examples/handoff/tables/columns.json](../examples/handoff/tables/columns.json) |
| `tables/owners.csv` | [examples/handoff/tables/owners.csv](../examples/handoff/tables/owners.csv) |
| `tables/segments.csv` | [examples/handoff/tables/segments.csv](../examples/handoff/tables/segments.csv) |
| `members.csv` | [workflows/examples/steward/members.csv](../workflows/examples/steward/members.csv) |
| `scope.json` | [workflows/examples/steward/scope.json](../workflows/examples/steward/scope.json) |

The first application is CRM data quality. Use the editable column map and three coordinated CSVs. A different steward must supply scope and membership from an independent export. Rebuilding a missing roster from the same table cannot establish completeness. The other 104 typed checks use the full operator interface.

**Change one thing in a practice copy.** Remove the final data row from the practice accounts table. Leave members.csv intact. The missing member must stop the population check, even if the issue counts look better.

[See the changed decision](changed-decision.json) · Expected state `UNVERIFIED`.

## What to take to the meeting

**Data steward** — Read `total_issue_flags` beside `distinct_affected`. Count each affected row once in `exposed_minor`. Reconcile the roster before anyone chooses a surviving record.

Resolve duplicate groups against an independently prepared roster. Count exposure once per row.

| What the command checks | What the owner still needs to establish |
| --- | --- |
| Population of accounts, owners and segments | Source independence |
| Duplicate groups and affected rows | Live permission |
| Exposure counted once per row | Authority to merge an account |

Read the two columns independently. They list the scope of the review and the questions outside it.

## Save the decision privately

Append `--save` and a new path outside the project to an example or folder run. For a separate receipt from the practice folder, run the line below.

~~~sh
python -I -B -S handoff.py --folder ../revenue-skills-input --save ../revenue-skills-decision.json
~~~

The result contains a state, an owner, the scope of the check and the next action. Completed checks also include facts and a fingerprint of the input bytes, controls, workflow and edition. A match supports repeatability. It cannot authenticate the person or system that supplied the files.

| Exit | Meaning | Owner action |
| --- | --- |
| 0 | REVIEW or successful setup | Read the evidence before approving any change. |
| 3 | HOLD | Keep the restriction in force. Follow the next action. |
| 4 | UNVERIFIED | Reacquire missing, changed or out-of-scope evidence. |
| 2 | INVALID or command error | Check the parameters, formats and output path. Ignore any incomplete output. |

Have the steward regenerate scope and membership independently. Recheck table headers, counts and cutoff.

A completed replay and a decision answer different questions. The replay can pass while the decision is HOLD. Missing evidence can also cause a parser to reject a file. Treat every nonzero status as a stop.

## Reproduce the supplied decision

~~~sh
python -I -B -S handoff.py --describe
python -I -B -S handoff.py --example
~~~

**HOLD** · Five flags affect two rows. Review $470 once.

The two candidates share a normalized external reference. One has more than one defect. Count exposed_minor across distinct affected rows, then take the group to a steward before merging.

[Inspect the fictional decision](example-decision.json). Resolve the highest-exposure identity groups against the steward roster. Count each row once.

## Local operating limits

- Only the named files are read from the input folder. Extra files are ignored. Use regular local files, up to 8 MiB each and 32 MiB combined. Individual engines can impose tighter limits.
- Review runs use a temporary local copy and reread the named inputs before returning facts. Use an approved temporary directory. An interrupted run can leave temporary files.
- Keep amounts in the reported currency and unit. Never add overlapping exposure across reports. A missing value is unknown.
- Keep the receipt private. It can expose commercial values even without raw rows. Recheck source freshness, permissions and earlier decisions before taking action. No command here sends, writes back to a provider or grants approval.

[Privacy and reporting](../SECURITY.md) · [Type and illustration notices](design/README.md)

[Bring decisions from several projects into one meeting](agenda.md).
