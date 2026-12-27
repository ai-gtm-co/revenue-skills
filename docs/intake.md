# Verify the export behind a comparison

[Workspace guide](workspace.md) · [Team reports](team.md) · [Local checks](../checks/check_intake.py)

Use an independent receipt for **each cut** before reporting movement or preparing a comparative seller handoff. An import plan describes column mappings. A later `--at` only changes the review clock. Neither establishes when a job ran or which deals it should have returned.

## Obtain separate evidence

Ask the export steward to record the actual job, reporting scope, cutoff, capture instant, complete page sequence and file hashes from the export system. Obtain the expected deal IDs from a separate population register at that cutoff. Include closed and zero-value deals. Never generate the expected roster by reading the file under test.

Keep the receipt outside the export directory. Obtain the expected job ID, scope and cutoff from the schedule or approved run record. Where possible, obtain the receipt digest through a separate trusted channel and pass it with `--receipt-sha256`. The local checks cannot authenticate the issuer, verify that the register was independent or detect coordinated edits to every input and its trusted reference. Protect the originals and workspace manifest in private storage.

This fictional `opportunities.csv` uses UTF-8, LF endings and a final newline.

~~~csv
Opportunity ID,OwnerId,StageName,Amount,CurrencyIsoCode,CloseDate
RED-001,R1,proposal,100.00,USD,2026-10-31
BLUE-002,R2,qualified,0.00,USD,2026-10-31
~~~

The corresponding fictional receipt covers a two-page export combined into one file.

~~~json
{
  "schema": "export-receipt/1",
  "basis": "independent_export",
  "job": "job-now",
  "scope": "private-north",
  "cut": "2026-10-16T20:00:00Z",
  "captured_at": "2026-10-16T19:58:00Z",
  "expected_pages": 2,
  "received_pages": [1, 2],
  "files": {
    "opportunities.csv": "fa5c4796f34835c492087713cad1e8b136c5e982b14b12b46864d0667e41afc9"
  },
  "deal_ids": ["BLUE-002", "RED-001"]
}
~~~

Use exactly these fields. Supply timestamps with a UTC offset. The cutoff must match the review time and offset. Capture must fall within the hour ending at the cutoff. Every page number from 1 through the expected count must appear exactly once. List every recognized input file, including supporting tables, with its exact relative path using forward slashes and lowercase SHA-256 of the original bytes.

Use printable strings of up to 160 characters without surrounding spaces for job, scope and IDs. Preserve case and leading zeros. Map deal IDs as text without lookups. Each ID must occur once across all deal tables and once in the separate roster. Order can differ. A sorted export needs a matching file digest.

## Build and inspect the workspace

From the library root, use Python 3.12 and a new output folder outside repositories.

~~~sh
python -I -B -S gtm.py workspace ../exports --at 2026-10-16T20:00:00Z --job job-now --scope private-north --receipt ../receipt.json --out ../current
python -I -B -S gtm.py report ../current --role finance --prior ../earlier --out ../movement.json
~~~

Build `../earlier` separately with its own evidence. Both receipts must cover the same scope, name distinct jobs and show that the new capture occurred after the earlier cutoff. Identical bytes are acceptable when a fresh receipt confirms an unchanged population. A reviewed `--plan` can be reused. Supply a new receipt for every job.

| Intake result | What to do |
| --- | --- |
| `UNAUTHENTICATED` | No receipt was requested. Explore the mapping or current worklist locally. Comparisons with this or a legacy workspace return `UNVERIFIED` and exit 4. |
| `CHECKED` | The evidence reconciles. Inspect the top-level state for other holds. A review grants no authority to act. |
| `UNVERIFIED` | Exit 4. Resolve the listed reasons. Requested tool inputs were withheld. Build a new cut after repair. |
| Top-level `INVALID` | Exit 2. Check the schema, supplied options, digest pin, files or destination. A malformed receipt cannot fall back to exploration. |

The CLI gives counts and reason codes. Review `report.json` and `issues.json` privately. Missing and extra counts include every unmatched occurrence. If a duplicate replaces a distinct deal, expect one missing and one extra occurrence. Both duplicate rows count toward `duplicate_rows`. Blank or invalid IDs require source-row repair. A matching roster can still fail when the workspace must exclude a deal.

The workspace keeps the exact `receipt.json` and, for ID differences, `intake-exceptions.json` with per-ID multiplicities for missing, extra, duplicated and repeated expected IDs. Restrict these files to the people repairing the export. Never forward the workspace as an audience report. Changing a bound file invalidates the workspace.

## Check a single deal table

For [triage](operations.md#see-what-was-left-out), add an independent `"deal_ids": ["BLUE-002", "RED-001"]` array to the separate `report-counts/1` control. Ordinary triage still accepts totals alone with identity `UNCHECKED`. The stricter `--strict` mode now requires matching IDs as well as matching counts, currencies, scope, date, page coverage and zero excluded rows. A mismatch returns exit 4 even if the amounts agree. Triage keeps sign-off disabled and does not establish export freshness. Use the two workspace receipts for comparisons.
