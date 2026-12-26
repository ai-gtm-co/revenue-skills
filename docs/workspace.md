# Start the day from a folder of exports

[Revenue Skills](../README.md) · [Example exports](../examples/workspace) · [Column formats](operations.md#read-the-plan-once-reuse-it-on-the-next-cut) · [Private storage](../SECURITY.md)

A seller has a meeting at 09:30, a follow-up due yesterday and an inbound lead whose response target just passed. The workspace links the records behind those commitments, ranks the work and shows what each specialist review still needs.

## Run the example

Use Python 3.12 or newer in a complete checkout. Use a private parent directory outside any repository.

~~~sh
python -I -B -S gtm.py workspace examples/workspace --at 2026-12-01T08:00:00-06:00 --out ../day
python -I -B -S gtm.py morning ../day --owner S1 --limit 3
python -I -B -S gtm.py context ../day --deal D11
~~~

The [meeting](../examples/workspace/activities.csv) starts at 15:30 UTC. At the review offset it lands at **09:30**. The [proposal](../examples/workspace/opportunities.csv) is worth **USD 24,500**. Its [Deal Desk option](../examples/workspace/approvals.csv) is `OP11`. The link lets the seller trace the term under discussion. It grants no approval.

| What the seller sees | Evidence | Decision |
| --- | --- | --- |
| Meeting T11 | D11, account A11 and contact C11 | Review the proposal and identify which decision the meeting needs. |
| Late follow-up D13 | Next step dated November 30 | Check the last conversation before rescheduling. |
| Inbound L11 | Due at 07:55 | Verify that the assigned seller has responded. |
| Close risk D12 | Close date passed and contact C12 is restricted | Resolve the restriction internally. No outreach. |
| Expansion A13 | An explicit signal and an existing open deal | Check D13 before opening another opportunity. |

Meetings stay on the calendar even when `--limit` shortens the worklist. Change the owner to `S2` to see a different day. Add `--json` for an agent or `--out ../brief.txt` to keep the brief off the terminal. Treat all files and terminal output as private.

## Bring your exports

Copy a single team's approved snapshot into a dedicated folder. Preserve IDs as text. Use stable file names between cuts. Exclude unrestricted notes, credentials, message bodies and unrelated customer data.

~~~sh
python -I -B -S gtm.py workspace ../exports
python -I -B -S gtm.py morning ../exports-workspace --owner R17
python -I -B -S gtm.py context ../exports-workspace --account A104 --out ../account.json
~~~

The first command creates a new sibling called `exports-workspace`. For a historical replay, pass `--at` with an explicit UTC offset. That instant anchors the day, deadlines and risk windows. Use exports frozen at the same instant. The tool cannot reconstruct what a live CRM looked like in the past. The fixed offset applies to the whole review.

Start with whichever tables you have. The reader recognizes common report labels and API fields. These canonical names make custom mapping easier.

| File | Identifiers and relationships | Fields that affect the brief |
| --- | --- | --- |
| `accounts.csv` | `account_id` | `owner`, `renewal_date`, `notice_days`, `risk`, `expansion` |
| `contacts.csv` | `contact_id`, `account_id` | `do_not_contact` |
| `deals.csv` | `deal_id`, `account_id`, `contact_id` | `owner`, `stage`, `is_closed`, `amount_minor`, `currency`, `close_date`, `next_step_date`, `last_activity`, `do_not_contact` |
| `activities.csv` | `activity_id`, linked `deal_id`, `contact_id` or `account_id` | `owner`, `kind`, `status`, `due_at`, `do_not_contact` |
| `leads.csv` | `lead_ref`, `account_id`, `contact_id` | `owner`, `status`, `due_at`, `do_not_contact`, `territory`, `arrived_at`, optional `received_ms` for routing |

**How restrictions travel.** A positive flag on a linked lead, contact, activity or deal takes precedence across that exact contact ID. The suppression review points to the positive source row. An activity on a restricted deal stays internal. Other people at the same account keep their own preferences. A missing restriction is never permission to contact someone.

**Which date to work from.** Supply `notice_days` in calendar days. The seller queue uses the same notice deadline as the [renewal review](team.md#renewal). Run the full review to identify missing terms. Use `arrived_at` with an explicit offset for response clocks. `received_ms` belongs to the routing replay.

After upgrading, inspect a new plan to pick up newly supported columns. Previously saved plans retain their reviewed mappings.

Use one row per primary ID. Use ISO dates for calendar fields. A timestamp needs a UTC offset. A date-only task is due at the end of that local day. Use explicit times for meetings. Boolean fields accept yes/no, true/false or 1/0. Deal values accept integer minor units or a reviewed major-unit mapping. The brief formats each deal in its own currency.

- Supply a stage or an explicit closed flag. Won, lost and closed deals leave the deal worklist. Map custom terminal stages or supply `is_closed`. An open activity can remain after a deal closes.
- Use meeting, demo, appointment, follow-up, call, email, reply, task, expansion, renewal or risk as activity kinds. Active activities and leads need a due time and a recognized status such as open, scheduled, pending or assigned. Completed or canceled items stay in the context. A missing activity owner can inherit the unique linked deal owner.
- The brief puts overdue commitments first, then urgent leads and risks. It checks for expired close dates, missing next steps within seven days of close, inactivity of 14 days and renewal dates within 30 days. Expansion requires an explicit signal. Risk takes precedence over expansion on the same account. Ties break by date, table and ID.
- A restriction on a linked contact changes the recommendation to an internal review. A blank permission field grants no consent. Check current restrictions independently. A seller filter organizes work and cannot enforce access control.

## Review a mapping and prepare the next cut

| Output | What to check |
| --- | --- |
| `plan.json` | Selected table roles, exact headers, field formats, alternatives and reader settings. Copy it outside the workspace before editing. |
| `report.json` | File fingerprints, row counts, suggested skill tables, matched workflow inputs and missing or ambiguous controls for all ten tools. |
| `issues.json` | Unassigned records, unreadable files, conflicting references and mapping errors. Row numbers count logical rows from the header at row one. |
| `context.json` | Linked records, original row locations and workflow references. The context command returns the full related account, including other owners. |
| `manifest.json` | Digests of the four files used for local change detection. Keep the workspace intact. The manifest cannot authenticate a source. |

For a custom header, change the corresponding `fields` entry in a copy of the plan. Keep the source header list intact. Set `role` to `accounts`, `contacts`, `deals`, `activities` or `leads` for an unrecognized file. An empty `fields` object requests suggestions for that role. Use `ignore` to exclude a file. For an unreadable sheet, correct `options` with settings such as `{"sheet": 2, "header_row": 3}`. Reinspect if the layout changes.

~~~json
{
  "owner": {"from": "Territory rep", "format": "text"},
  "stage": {"from": "Phase", "format": "stage", "lookup": {"10": "discovery", "90": "closed won"}},
  "close_date": {"from": "Decision date", "format": "dmy"}
}
~~~

Reuse the reviewed plan with the same file names and header sets. A changed column or sheet layout stops reuse. Select only the tools allowed to receive these inputs.

~~~sh
python -I -B -S gtm.py workspace ../exports --plan ../reviewed-plan.json --prepare weekly-close --out ../next-cut
~~~

`--prepare` accepts a repository name or `all`. It writes available files under `inputs/<tool>/` in the new workspace. Exact native files are copied in full. Keep CRM migration tables under `exports/source/` and `exports/staged/`. A malformed file at an expected path must be corrected before that input can run. Keep `approval-graph/readback.json` separate from `delivery-recovery/correction.json`. Use the [correction route](routes.md#trace-a-correction) to deliberately share one verified event. Put them at their canonical paths, such as `weekly-close/previous.csv`, when file names overlap. Native inputs stay separate from seller tables. An approved projection can build the current Weekly Close snapshot or Lead Routing arrivals from mapped fields. Row completeness and IDs matter. Preserve the routing clock's original millisecond scale.

Check `report.json` before running [the receiving tool](routes.md). A complete file set means the expected inputs were found. Each tool still verifies business rules, permissions, scope and evidence. Missing rosters, approval decisions, historical snapshots and territory policies are never generated. Use [the single-file inspector](operations.md) for more mapping options.

## Trace one record across tools

`context` takes one of `--account`, `--contact`, `--deal`, `--activity` or `--lead`. IDs are case-sensitive. Keep a single ID namespace for each entity in a workspace. Duplicate keys and conflicting parents are held for review. Matching never relies on names or email domains. If the entire contacts export is missing, a deal can still appear with a warning and unknown contact status. If the contacts file exists but a referenced ID cannot be resolved, the conflicting row is excluded.

Use a reviewed [links.csv](../examples/workspace/links.csv) in the export folder when a workflow has a separate ID namespace. The columns are `tool,reference,entity,id`. Each tool reference must appear exactly once in both its source and the crosswalk. The target must resolve to one record. For a forecast history with repeated deals, supply a single scoped cut for linking. Unresolved links stay in the issues file.

| Tool | Source reference |
| --- | --- |
| Revenue Skills | `tables/accounts.csv` account ID |
| CRM Diff | `exports/source/deals.csv` record ID |
| Weekly Close | `current.csv` deal ID |
| Forecast Backtest | `history.csv` deal |
| Lead Routing | `arrivals.csv` lead reference |
| Reply Desk | `cases.csv` case ID |
| Deal Desk | `approvals.csv` option ID |
| Sales Claim Checker | `delta.json` claim |
| Approval Graph | `queue.json` item reference |
| Delivery Recovery | `correction.json` receipt reference |

Links point to original input records. Use [evidence replay](operations.md#carry-one-decision-across-tools) to check the associated decisions. The commands run locally and have no authority to contact anyone or update a system.

A review exits 0. A coverage hold exits 3 and still saves the workspace. Invalid input exits 2. Use up to 100 supported files totaling 96 MiB, with a 32 MiB cap per input or output. Keep every workspace in a restricted directory and remove it according to your retention policy.

## Carry an approved column map into a specialist review

Keep the files in their original named packet, for example exports/weekly-close/current.csv. Run the tool's map command in its own checkout and review all mapped and ignored headers. Check that amounts are already in the units the tool requires. A column mapping renames fields only. Save the approved map beside the export folder, run the native preflight with that map, then from Revenue Skills run the following commands.

~~~sh
python -I -B -S gtm.py workspace ../exports --packet-map ../weekly-map.json --out ../inspect
python -I -B -S gtm.py workspace ../exports --packet-map ../weekly-map.json --plan ../inspect/plan.json --prepare weekly-close --out ../review
python -I -B -S gtm.py run-all ../review --only weekly-close --out ../result
~~~

Pass the same map when preparing a reviewed cut. Repeat the option once per tool if needed. The workspace saves the exact reviewed bytes, checks the header set and binds the native receipt to the same map. For the original unprepared packet, supply the exports folder to run-all with --exports. A revised mapping or header set requires a fresh inspection. A completed review can still hold a deal for an operator.
