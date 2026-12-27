# Run a team review

[Revenue desk](desk.md) · [CRM mapping](workspace.md) · [Operating policy](../examples/operating-policy.json) · [Safe storage](../SECURITY.md)

Start from the Revenue Skills folder with Python 3.12. Keep reports, exports and every review folder outside Git. Every output path below must be new. Choose one workflow and use one cutoff, business unit and population throughout it.

## Try a renewal review in a minute

~~~sh
python -I -B -S gtm.py workspace examples/renewal --at 2026-12-01T08:00:00-06:00 --out ../contracts
python -I -B -S gtm.py run-all ../contracts --recipe renewal --out ../notices
python -I -B -S gtm.py dashboard ../contracts --run ../notices --out ../renewals.html
~~~

Open `../notices/renewals.csv`. A12 passed its November 3 notice deadline. A11 needs review before December 26. A13 has no notice period. The run returns `UNVERIFIED` so that nobody treats an unknown notice window as zero days. Open **Reviews** in the HTML file for counts and the next step.

## Set up specialist reviews

The renewal review works on its own. For the other recipes, install the companion folders beside this checkout once. The first command downloads pinned public sources and needs a network connection. If the matching folders are present, skip straight to `--check`. Use Node.js 22.18 or later for Reply Desk and Deal Desk.

~~~sh
python -I -B -S setup_routes.py all
python -I -B -S setup_routes.py all --check
~~~

To keep existing checkouts untouched, pass `--tools-dir ../tools` to setup and to `run-all`. Use an empty trusted parent. Keep the files unchanged, including line endings. [Revision list](../tools/routes.lock.json)

**Prepare your inputs.** Each linked README below gives a field map and a command to create a sample packet. Create `../packets` once, then use one subfolder per tool, such as `../packets/weekly-close/current.csv`. The account quality packet uses `python -I -B -S agent.py init ../packets/revenue-skills` from this repository. Keep samples completely separate from actual work. For a live business review, supply every required file from approved exports and independent controls. No live account connection is needed.

~~~sh
python -I -B -S gtm.py workspace ../packets --out ../cut
~~~

Read `issues.json` and `report.json` before proceeding. Resolve duplicate matches with the exact subfolder names. The [workspace guide](workspace.md) explains how to map a raw CRM export. To stage a mapped file after checking the plan, use `gtm.py workspace ../packets --plan ../cut/plan.json --prepare all --out ../prepared` and run against `../prepared`. A single raw CRM export cannot establish independent control totals, permissions or historical outcomes.

## Choose the decision

### Inbound

**Routing operations** needs [lead arrivals and territory revisions](https://github.com/samuelgtm/lead-routing) and [the decision queue, register and readback](https://github.com/MotiveGraph/approval-graph).

~~~sh
python -I -B -S gtm.py run-all ../cut --recipe inbound --exports ../packets --out ../inbound
~~~

Compare the share of arrivals with usable evidence against elapsed coverage. Route unresolved arrivals for manual review. Match their references against the approval queue before reassigning dependent work. A coverage percentage alone cannot identify an approved owner.

### Outbound

**The campaign owner** needs [claims and permission revisions](https://github.com/samuelgtm/sales-claim-checker), [replies, plans and suppression controls](https://github.com/ai-gtm-co/reply-desk) and [the original delivery and readback evidence](https://github.com/MotiveGraph/delivery-recovery).

~~~sh
python -I -B -S gtm.py run-all ../cut --recipe outbound --exports ../packets --claim-at 28 --out ../outbound
~~~

Replace example tick `28` with the actual permission clock. Review known stops first. Withhold unsupported claims and isolate uncertain deliveries by event ID. A missing acknowledgement leaves the outcome unknown. Verify original effects before considering a retry.

### Prepare a dated handoff

Use two [receipt-checked workspaces](intake.md) for the same reporting scope. Choose the earlier and later cut explicitly. Keep each output outside both workspaces. For a Friday close with a meeting the following Monday, run these commands from the repository root with your own date and owner.

~~~sh
python -I -B -S gtm.py report ../today --role revops --prior ../earlier --out ../coverage.json
python -I -B -S gtm.py report ../today --role seller --owner S1 --prior ../earlier --through 2027-03-15 --out ../s1.json
~~~

The seller keeps today's priorities. The handoff adds open deals newly transferred from a named owner and upcoming next steps through the chosen day inclusive. A deal already on the list gets a reason on its existing row. Review contact restrictions internally and confirm the current recipient. No file grants permission to send. Missing or inconsistent comparison evidence withholds the supplement and returns UNVERIFIED. Resolve other coverage issues even if the supplemental rows are present.

The CRO, Finance and RevOps reports reconcile priced open value by currency across assigned and unassigned deals. The team keeps unassigned exposure while the seller queue excludes it. Check the counts against rejected source rows before sign-off. Finance separates CRM outcomes at the previous open value. Reconcile actual postings to Finance before using a win for bookings. For executive use, separate verified bookings, remaining target, conditional upside and the evidence cutoff. A manager label or an activity date alone cannot show that a buyer signed.

### Forecast

**Sales operations** needs [both pipeline snapshots, policy and controls](https://github.com/ai-gtm-co/weekly-close) and [frozen weekly selections with outcomes](https://github.com/ai-gtm-co/forecast-backtest).

~~~sh
python -I -B -S gtm.py run-all ../cut --recipe forecast --exports ../packets --out ../forecast
python -I -B -S gtm.py dashboard ../cut --run ../forecast --out ../forecast.html
~~~

Separate movement from rule changes in each currency. Inspect unresolved amounts before comparing captured wins at a fixed review budget. Keep the baseline when the later cohort reverses the result or outcomes are incomplete.

### Migration

**The migration steward** needs the [account quality population](bring-your-data.md) and [source and staged records, manifests, identity crosswalk and ownership controls](https://github.com/samuelgtm/crm-diff).

~~~sh
python -I -B -S gtm.py run-all ../cut --recipe migration --exports ../packets --out ../migration
~~~

Start with duplicate exposure. Trace disputed records through the crosswalk to the correct site and owner even when totals agree. Resolve discrepancies in staging and rerun a fresh export before cutover.

### Renewal

Use the [sample header](../examples/renewal/accounts.csv) and the three commands above with your own account folder and cutoff. Supply one row per account with one current contract. `notice_by` subtracts calendar days from the renewal date. Check the next 30 days, missing owners, unverified terms, overdue notices and risk flags. Verify amendments and any business-day exceptions against the signed agreement before action. Duplicate account IDs are quarantined.

## Read a run

Without `--recipe` the runner checks the ten native tools when inputs match. Require specific checks with repeated `--only`. Pass `--deal-at` in quote minutes and `--claim-at` in permission ticks when those packets are present. Missing clocks never default to the example values.

`run.json` contains source fingerprints, check states, actual findings and native receipts. `digest.txt` detects accidental edits. Use `dashboard --run` with the same cut. Each tool evaluates its own packet. Confirm matching account IDs and cutoff times across packets yourself. The runner does not infer joins, apply changes or issue approvals.

| Exit | Meaning | Next step |
| --- | --- | --- |
| 0 · REVIEW | Results ready for a person | Review evidence and scope |
| 2 · INVALID | A contract or input failed | Correct it and rerun |
| 3 · HOLD | A business exception is present | Assign a reviewer |
| 4 · UNVERIFIED | Evidence or installation is incomplete | Restore missing evidence or validate the pinned tools |

`NOT_APPLICABLE` means an optional tool had no matching input. A required recipe step cannot be skipped. A nonzero exit can still produce a useful report. Inspect the output before proceeding.

## Reuse your operating rules

Copy the [policy example](../examples/operating-policy.json) into private storage. Keep `schema` and `revision`. Omit any optional section that your team does not use. Supply `calendar` and `sla_minutes` together.

~~~sh
python -I -B -S gtm.py workspace ../exports --at 2026-12-01T08:00:00-06:00 --policy ../policy.json --out ../mapped
python -I -B -S gtm.py workspace ../exports --at 2026-12-01T08:00:00-06:00 --policy ../policy.json --plan ../mapped/plan.json --prepare all --out ../today
~~~

- `stage_aliases` maps every exact source value to a stage. Use `won` or `lost` for terminal codes. Review unknown codes and conflicting close flags in `issues.json`.
- `territories` maps each territory to eligible owner IDs. Unknown territories and ineligible assignments stay out of seller queues.
- `arrived_at` requires an offset. The response clock runs during one daily interval on ISO weekdays, excluding listed holidays. The earlier of the supplied and calculated deadlines wins. The cutoff offset stays fixed. Reconcile daylight-saving transitions separately.
- `approval_major` holds proposed CRM edits at or above each currency limit, and when pricing or the currency limit is missing. The desk drafts an approval request and holds the affected deal out of ranked action slots. A local decision never grants approval.
- A saved plan pins the policy bytes. After changing a policy, inspect a fresh cut. These rules govern the workspace. Specialist packets retain their own source controls.

## Carry decisions into the next review

~~~sh
python -I -B -S gtm.py decisions ../today --scope central --out ../book
python -I -B -S gtm.py decisions ../today --scope central --previous ../book --updates ../reviewed.csv --out ../book2
python -I -B -S gtm.py dashboard ../today --decisions ../book2 --out ../team.html
~~~

Copy `../book/updates.csv` to `../reviewed.csv`. Keep the supplied IDs and revisions. Complete only reviewed rows with a status, reviewer ID, offset timestamp and short evidence reference. Preserve `register.csv` and `history.json`. Use later timestamps for later transitions. Repeat the same `--changes` file and owner filter on matching commands if used.

A proposal can be `ACCEPTED` or `REJECTED`. Record `COMPLETED` only after verifying the outcome separately. A closed decision can be `REOPENED`. On the next cut, use the same scope and `--previous ../book2`. A changed or returning proposal reopens. Sorting the source CSV alone preserves a recorded decision. The exact evidence location still matters for saved selections. Recreate a selection after reordering rows. Use the same seller and decision book scope when exporting it.

Supply `--previous` when recording updates. Keep the same workspace for a second review of the same cut, or build a later cut at or after the last decision time. Older books use exact revisions until their first matching review after the upgrade. Missing items remain visible in history. Held proposals cannot advance to acceptance. Keep the original book for audit.

For connected reviews, keep a [private route history](routes.md#reopen-a-decision-history) alongside the book. Reopen any two cuts to check which holds transferred, cleared or returned before recording a decision.

## Send each reviewer the right detail

Use a team book for operations and comparable, earlier workspace snapshots for pipeline movement. Keep generated files private. Substitute real owner IDs and cuts.

~~~sh
python -I -B -S gtm.py report ../today --role seller --owner S1 --out ../seller.html
python -I -B -S gtm.py report ../today --role revops --decisions ../book2 --out ../ops.html
python -I -B -S gtm.py report ../today --role cro --prior ../earlier --out ../outlook.html
python -I -B -S gtm.py report ../today --role finance --prior ../earlier --out ../bridge.json
~~~

The seller receives assigned work. Seller dashboards exclude team tool results. Use `--run` on the team dashboard without `--owner`. The Reviews tab shows all findings for the run even while browsing a single owner in the team view. Operations sees coverage and decision counts. Add `--run` from the same workspace for specialist findings. The CRO sees aggregate pipeline by currency, including past-due and upcoming close dates. Finance can reconcile opening value through additions, price changes, closures, missing records, reopenings and currency changes. A disappearance is never booked as a win. Changed policy revisions, an empty comparison cut or missing open deals make the movement unverified, including a missing deal valued at zero. Use `.html` or `.json` for any role. Check the recipient manually. These files provide no access control.
