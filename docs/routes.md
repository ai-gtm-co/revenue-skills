# Connected revenue reviews

From a complete Revenue Skills checkout in a writable parent folder, run one command.

```sh
python -I -B -S setup_routes.py all
```

Use Python 3.12 or newer. The full set also needs Node.js 22.18 or newer. Setup checks the runtimes, downloads only missing public sources from GitHub and verifies their contents against [pinned revisions](../tools/routes.lock.json). It creates nine sibling source folders. It never installs system packages or replaces an existing checkout. A mismatch means you should keep your existing work and [install into a new folder](upgrade.md). Each project retains its own terms.

For one route use `python -I -B -S setup_routes.py correction`. Append `--check` for a local check with no downloads. To update a manually maintained checkout, review the selected revision yourself. The runner executes local code in the sibling folders you trust.

[Download the offline explorer](../Explorer.html) · [Blank CSV files and field guides](templates.md)

## Choose the decision

Read each diagram as a series of checks. Inbound and terms run two checks inside one tool, followed by Approval Graph. Correction shares a queue and a readback. Outbound, pipeline and quality each collect separate findings. No result authorizes a write.

[Moving from an earlier installation](upgrade.md) · [Agent commands](agent-run.md)

### Correction

**A corrected office changes an approval**

```mermaid
flowchart TD
    A["Deal Triage<br/>Schedule the dispute"]
    B["Approval Graph<br/>Trace affected approvals"]
    C["Delivery Recovery<br/>Rehearse recovery"]
    A -->|Same queue| B
    B -->|Same readback| C
```

Territory operations checks who can review the case. The approval owner traces the correction before the integration owner tests recovery. The queue and readback are shared.

[Deal Triage](https://github.com/samuelgtm/lead-routing/blob/main/deal-triage/docs/starter.md) · [Approval Graph](https://github.com/MotiveGraph/approval-graph/blob/main/docs/starter.md) · [Delivery Recovery](https://github.com/MotiveGraph/delivery-recovery/blob/main/docs/starter.md)

`python -I -B -S connect.py example correction`

### Inbound

**Which fallback arrivals have a staffed case?**

```mermaid
flowchart TD
    subgraph LR1["Lead Routing"]
        A["Replay territory coverage"] -->|Confirmed lead and case links| B["Deal Triage"]
    end
    B -->|Same queue export| C["Approval Graph"]
```

[Lead Routing and Deal Triage](https://github.com/samuelgtm/lead-routing/blob/main/docs/combined.md) share one packet in `lead-routing/`. Supply the identical queue export as `lead-routing/branch-queue.json` and `approval-graph/queue.json`. The latter also needs an independently prepared [readback and register](https://github.com/MotiveGraph/approval-graph/blob/main/docs/bring-your-data.md). Different queue files or an unrelated case mark the relationship UNVERIFIED. Individual findings remain available. A staffed case remains on hold until the required evidence is reviewed.

`python -I -B -S connect.py example inbound`

### Outbound

**Which follow-ups need to stop?**

```mermaid
flowchart TD
    A["Sales Claim Checker<br/>Check the source"]
    B["Reply Desk<br/>Respect contact stops"]
    C["Delivery Recovery<br/>Check delivery evidence"]
    A -.-> B
    B -.-> C
```

Use the current source permission, then inspect suppression evidence. Only rehearse recovery for an identified event with its original receipt.

[Sales Claim Checker](https://github.com/samuelgtm/sales-claim-checker/blob/main/docs/starter.md) · [Reply Desk](https://github.com/ai-gtm-co/reply-desk/blob/main/docs/starter.md) · [Delivery Recovery](https://github.com/MotiveGraph/delivery-recovery/blob/main/docs/starter.md)

`python -I -B -S connect.py example outbound`

### Pipeline

**Will the pipeline change survive review?**

```mermaid
flowchart TD
    A["CRM Diff<br/>Check the migration"]
    B["Weekly Close<br/>Explain the bridge"]
    C["Forecast Backtest<br/>Check the ranking"]
    A -.-> B
    B -.-> C
```

Use the [strict weekly review](#prove-which-deals-the-close-covers) to reconcile the migration and close at one cutoff. Evaluate the ranking separately on frozen history before reallocating review capacity.

[CRM Diff](https://github.com/samuelgtm/crm-diff/blob/main/docs/starter.md) · [Weekly Close](https://github.com/ai-gtm-co/weekly-close/blob/main/docs/starter.md) · [Forecast Backtest](https://github.com/ai-gtm-co/forecast-backtest/blob/main/docs/starter.md)

`python -I -B -S connect.py example pipeline`

### Quality

**Can this export support a close?**

```mermaid
flowchart TD
    A["Revenue Skills<br/>Check membership"]
    B["CRM Diff<br/>Reconcile the migration"]
    C["Weekly Close<br/>Verify the close"]
    A -.-> B
    B -.-> C
```

Compare the independent account register and migration roster before drawing a conclusion from a weekly bridge. Keep unresolved balances separate by currency.

[Revenue Skills](../docs/starter.md) · [CRM Diff](https://github.com/samuelgtm/crm-diff/blob/main/docs/starter.md) · [Weekly Close](https://github.com/ai-gtm-co/weekly-close/blob/main/docs/starter.md)

`python -I -B -S connect.py example quality`

### Terms

**Can the seller wait for a reply without losing the fallback?**

```mermaid
flowchart TD
    subgraph DD["Deal Desk"]
        A["Price commitments"] -->|Current quote and clock| B["Wait or Act"]
    end
    B -.-> C["Approval Graph"]
```

[Deal Desk](https://github.com/MotiveGraph/deal-desk/blob/main/docs/combined.md) reads `deal-desk/approvals.csv` and `deal-desk/policy.json`. Use the strict offer contract and a separate register for an identified quote. The [approval register](https://github.com/MotiveGraph/approval-graph/blob/main/docs/starter.md) supplies evidence about a branch correction. Shared context does not grant offer approval.

`python -I -B -S connect.py example terms`

## Keep tools grouped by owner

For a checked-out portfolio organized as `OWNER/REPOSITORY`, run these commands from `ai-gtm-co/revenue-skills`. The path `../..` must point to the common parent of `ai-gtm-co`, `MotiveGraph` and `samuelgtm`. The grouped layout only checks installed tools. It never downloads into another owner’s directory. The default flat setup still works for a new installation.

~~~sh
python -I -B -S setup_routes.py all --check --tools-dir ../..
python -I -B -S connect.py example terms --tools-dir ../..
python -I -B -S replay.py terms --stage after --brief --tools-dir ../..
~~~

The fictional offer reaches review. The independent approval stays on hold, so the route exits 3. To reproduce the distribution from clean Git checkouts, run `python -I -B -S tools/build_release.py ../../../new-release --by-owner` with a new output folder.

## Inspect what the route actually joined

The review-route/2 receipt preserves each step's state, code revision, evidence hashes, control fingerprint and a separate owner task key. Look at relationship before relying on a combined finding. SHARED_CONTEXT lists the specific checked keys. INDEPENDENT collects separate findings. UNVERIFIED means a required connection was missing or disputed, even if another step is on HOLD. Every command is review-only.

~~~sh
python -I -B -S connect.py init terms ../quotes --strict
python -I -B -S connect.py run terms ../quotes --reference ../deal-desk/examples/reviewed-offer.json --save ../terms.json
python -I -B -S connect.py run terms ../quotes --reference ../deal-desk/examples/reviewed-offer.json --expect ../terms.json
~~~

The reference in this command is for the bundled example only. For your review use an independent approved register outside the packet, including a context entry that names the exact quote, revision, object, branch reference, snapshot and approval ID. Replace the fictional scope, case ID, evidence revision and optional assignments in context.json. Keep the case ID stable for one incident. The assignment controls the work queue, never permission to change an account. Use one reviewer ID per assigned tool. IDs start with a letter or digit, use at most 80 ASCII letters, digits, dots, underscores or hyphens, and name only tools in that route. Omit an assignment to use its default queue. An invalid assignment stops before the first review runs.

A changed packet during execution withholds task output. A changed input revision at resume returns `STALE_RECEIPT`. If the saved receipt itself disagrees with an unchanged replay, `RECEIPT_MISMATCH` also withholds the results. These are consistency checks. A receipt alone cannot establish who authorized a reviewer or signed a reference.

Each route freezes every required input, control and approved column map before running any step. Its execution folder contains only those files. Recheck after the run and compare the evidence fingerprint on resume. If anything changed, start a fresh review. Changing the owner changes the evidence edition while preserving the task key. Old independent packets cannot establish a joined approval. Run the [paired offer check](https://github.com/MotiveGraph/deal-desk/blob/main/docs/combined.md) for a price and timing decision.

## Compare two saved reviews

Keep each receipt with the **original packet for that review**. Use the full JSON from `connect.py run --save` or its `review-route/2` receipt. A `decision-replay/1` summary omits evidence needed for comparison. The command reads both sides, replays the pinned tools in temporary folders and prints to stdout. It has no save or dispatch option.

~~~sh
python -I -B -S connect.py compare --before ../first.json ../first --after ../second.json ../second
~~~

For `terms`, also pass `--before-reference FILE --after-reference FILE`. Use the independently reviewed register for each side, outside its packet. The same file works when the register has not changed. Add `--brief` for the operator view. Add `--tools-dir ../..` for the grouped layout.

### Try the fictional quote in PowerShell

Run from the grouped hub. For flat siblings set `$tools = ".."` and `$reference = "../deal-desk/examples/reviewed-offer.json"`. The example creates a new temporary workspace and leaves both packets there for inspection. Both saves and both comparisons intentionally exit 3.

~~~powershell
$tools = "../.."
$reference = "$tools/MotiveGraph/deal-desk/examples/reviewed-offer.json"
$work = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $work | Out-Null
foreach ($stage in "before", "after") {
    $packet = "$work/$stage"
    python -I -B -S connect.py init terms $packet --strict --tools-dir $tools
    $path = "$packet/deal-desk/policy.json"
    $data = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
    $data.policy.delay = if ($stage -eq "before") { 3 } else { 2 }
    [IO.File]::WriteAllText($path, ($data | ConvertTo-Json -Depth 10))
    python -I -B -S connect.py run terms $packet --reference $reference --save "$work/$stage.json" --tools-dir $tools
}
$pair = @("--before", "$work/before.json", "$work/before",
          "--after", "$work/after.json", "$work/after",
          "--before-reference", $reference, "--after-reference", $reference, "--tools-dir", $tools)
python -I -B -S connect.py compare @pair
python -I -B -S connect.py compare @pair --brief
~~~

At minute seven, a three-minute wait reaches expiry. Waiting two minutes moves Deal Desk from HOLD to REVIEW. Approval Graph still needs the **Approval register owner** to review dependencies. The whole route stays HOLD and approval stays `NOT_GRANTED`.

### Read the comparison

The JSON uses the `revenue-agent/1` envelope with `comparison` set to `review-route-comparison/1`. `before` and `after` describe the whole route. `state` and the exit code follow the second review. REVIEW exits 0 and HOLD exits 3. Neither grants permission.

- `changed_inputs` lists changed packet paths, including controls, maps, context and the separate register (`@reference`). The two evidence hashes identify the route editions.
- `changes` matches tasks by `task_key`. Each row separates reassignment, step evidence, state and blockers. Held steps include reason codes and selected counts when available. A reviewer change can change the route fingerprint while leaving step evidence and the task key intact.
- `held` lists all current holds, including unchanged ones. `next_owner` and `next` follow the first held step in route order, or the first review when none is held. Comparing a review to itself gives an empty `changes` list and keeps existing holds visible.

Supply a scoped `context.json` for each side. For linked routes the case ID must match the branch reference. Legacy independent inbound and terms packets cannot establish that link. Pipeline, quality and outbound checks stay independent. Each tool's JSON inputs keep their own declared scope, case ID and currency across reviews. The tools can cover different populations from one another.

Different routes, scopes, cases, linked decision identities or unsupported receipt schemas are INVALID (2). Missing or ambiguous task keys, stale packets or revisions, altered results and unverified links withhold task output (UNVERIFIED, 4). Each side must reproduce its own inputs, tool revisions, decisions and assignments, including the saved wrapper's steps and actions when present. The quality route also checks the hub entry points, so a code update can require fresh receipts.

Keep the original evidence trusted and separate. Replay cannot authenticate the reviewer, establish source independence or prove an export is current in another system. No messages, approvals or record changes occur.

With all companions installed as siblings, run `python -I -B -S checks/check_route_compare.py` to test all six routes offline. Add `--tools-dir ../..` for the grouped layout.

## Reopen a decision history

Keep one private JSON index per route and decision, alongside the [team decision book](team.md#carry-decisions-into-the-next-review). The index records where to find each original packet, saved receipt and independent register. It also records the evidence fingerprint, receipt digest, scope, case, review revision and verified tool editions. It does not copy the evidence or change proposal statuses.

### Try four fictional weeks

Run from the hub with the grouped tools installed. For flat siblings, omit `--tools-dir ../..`. Choose a new folder outside all Git checkouts.

~~~powershell
$work = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
python -I -B -S checks/check_route_history.py --demo $work --tools-dir ../..
$book = "$work/history.json"
python -I -B -S route_history.py list $book --tools-dir ../..
python -I -B -S route_history.py compare $book week-1 week-2 --brief --tools-dir ../..
python -I -B -S route_history.py compare $book week-2 week-3 --brief --tools-dir ../..
python -I -B -S route_history.py compare $book week-3 week-4 --brief --tools-dir ../..
~~~

| Cut | Route | What happened to the same Approval Graph task |
| --- | --- | --- |
| week-1 | HOLD | A correction affects a fact the approval depends on. |
| week-2 | HOLD | The review transfers to `reviewer-2`. Step evidence stays the same. |
| week-3 | REVIEW | Only currency matters to the revised approval. The correction leaves currency intact, closing the hold. |
| week-4 | HOLD | The register again depends on the corrected fact. The hold reopens. |

`list` shows the task key under `opened`, `transferred`, `closed` and `reopened` in import order. Closure here means a hold cleared for review. No approval was granted. Choose any two exact cut IDs in either order. Omit `--brief` for the [same comparison JSON and exits](#read-the-comparison) as `connect.py compare`. Comparing a cut with itself keeps current holds visible and shows no changes.

### Add an original review

Use the saved results and packets from the [two-review example](#try-the-fictional-quote-in-powershell) with that example's `$work`, `$reference` and `$tools` variables. Keep the register outside **all** packets. Supply the corresponding independent file at each cut, even if its contents stayed the same. Omit `--reference` for routes other than `terms`.

~~~powershell
$book = "$work/quote-history.json"
python -I -B -S route_history.py add $book first "$work/before.json" "$work/before" --reference $reference --tools-dir $tools
python -I -B -S route_history.py add $book second "$work/after.json" "$work/after" --reference $reference --tools-dir $tools
python -I -B -S route_history.py compare $book first second --brief --tools-dir $tools
~~~

The first `add` creates the file in an existing private directory. Import cuts in review order. Use distinct labels of up to 80 letters, digits, dots, hyphens or underscores, beginning with a letter or digit. `new_tasks` counts previously unseen task keys. Reimporting the same evidence, even with another label, returns `DUPLICATE` and the original cut ID with zero new cuts and tasks. Reusing a label for different evidence fails. Successful imports and listings exit 0.

Every command replays the whole book offline. Keep original files at their indexed absolute paths and keep the pinned tools available. If an input disappears, check `cut` and `file` in the error and restore that exact file. Changed evidence, ambiguous tasks, altered results or tool drift withhold the listing and comparison. A mismatched route or decision needs its own index. Failed imports leave the book unchanged.

Protect the index, receipts, packets and registers together. The index contains private paths and identifiers. Its checksum detects edits but cannot authenticate a replacement book, prove reviewer independence or establish that a source is still current. No database, dispatch or live lookup is involved. Run `python -I -B -S checks/check_route_history.py --tools-dir ../..` without `--demo` for the regression checks in a temporary folder.

## Trace a correction

Run from Revenue Skills with Python 3.12. Install the runtime listed by each tool. Routes containing JavaScript tools also use Node.js 22.18.

```sh
python -I -B -S connect.py describe
python -I -B -S connect.py init correction ../case
python -I -B -S connect.py run correction ../case --save ../review.json
```

The starter uses fictional evidence. For a live review replace `approval-graph/queue.json`, `register.json` and `readback.json` together under the case folder. Set the staffing and time in `controls.json`. Deal Triage schedules the queue. Approval Graph reads the same queue and the correction to identify dependent approvals. Delivery Recovery rehearses a lost reply from the exact same readback. A successful recovery rehearsal leaves the territory hold in place.

## Run a weekly review

```sh
python -I -B -S connect.py init pipeline ../week
python -I -B -S connect.py run pipeline ../week --save ../week-review.json
```

Replace every starter file before using supplied evidence. Each tool has its own folder and independent controls. For a saved column mapping, place `weekly-close.columns.json` or the corresponding tool name in the packet root next to `controls.json`. Match populations and dates before interpreting results together.

Outbound, ordinary pipeline and quality organize independent reviews into one ordered work list. They do not infer identity, generate missing approvals or convert one tool’s result into another tool’s evidence. For example, a forecast comparison needs history beyond a pair of snapshots.

Read `actions` for owner assignments, `steps` for full results and `pending` for skipped reviews. A hold persists across subsequent checks. Invalid or unverified input stops the route. Exit codes follow [the agent interface](agent-run.md). Every path ends in review. No messages, reservations or CRM writes occur.

### Prove which deals the close covers

Run from Revenue Skills with the pinned companions installed as siblings. Append `--tools-dir ../..` to each command for an installation grouped by owner. All checks run locally. Keep the packets, receipts, index and temporary files in approved private storage outside Git and the tools.

~~~sh
python -I -B -S setup_routes.py pipeline --check
python -I -B -S connect.py example pipeline --strict
~~~

**The fictional close matches three deals.** Read `receipt.relationship.shared.population` in the JSON. At the November 30 cutoff, the USD book has 4,672,401 cents including 22,400 already won. The new rule reports 4,650,001 USD cents and 1,824 EUR cents. The scope entry explains why one deal appeared since the previous week. The close is ready for review. CRM Diff still holds a branch dispute and Forecast Backtest still holds a ranking change. Expect **HOLD (3)** for the route. No step authorizes approval or a write.

#### Reopen a one-cent correction

Create two fresh fictional packets. In `../first/weekly-close/current.csv` only, change `4650001` to `4650002`. Leave the second packet intact. Run the remaining commands even when a review exits 3.

~~~sh
python -I -B -S connect.py init pipeline ../first --strict
python -I -B -S connect.py init pipeline ../fixed --strict
~~~

~~~sh
python -I -B -S connect.py run pipeline ../first --strict --save ../first.json
python -I -B -S connect.py run pipeline ../fixed --strict --save ../fixed.json
python -I -B -S route_history.py add ../history.json first ../first.json ../first
python -I -B -S route_history.py add ../history.json fixed ../fixed.json ../fixed
python -I -B -S route_history.py list ../history.json
python -I -B -S route_history.py compare ../history.json first fixed --brief
~~~

Only Weekly Close moves from HOLD to REVIEW. The other two holds persist. The [history index](#reopen-a-decision-history) replays every original packet, including the reviewed mapping and exact tool revisions. Retain all originals. An unverified cut cannot enter history. Run `python -I -B -S checks/check_close_population.py` to exercise this correction and the refusals automatically in temporary folders.

#### Prepare a supplied cut

1. Start with a new strict packet. Replace all three tools’ fictional evidence. Supply CRM Diff’s paired full exports, confirmed `map.json`, crosswalk, registry and independent steward roster. The roster resolves aliases before comparison. Use the reviewed CRM export map directly. An additional `crm-diff.columns.json` is unsupported here.
2. Supply Weekly Close’s previous and current exports, independent control and policy. Use the staged system as `policy.source` and the exact CRM cutoff as `policy.current`. Include the full canonical deal roster, including closed deals. Use integer hundredths in USD, EUR, CAD or GBP. Weekly stages other than `won` and `lost` count as open before applying the close window and reporting rule. Record evidence for every membership change. Review and approve `weekly-close.columns.json` even for identical headers.
3. In `context.json`, set `case_id` to the CRM workspace, `scope` to the common scope and `revision` to the cut label. Have the reviewer maintain `weekly-close.population` in `controls.json` against the original sources. Verify both system names, workspace, scope, UTC cutoff, full population, currency scale 2 and `close_revision` from the weekly policy. Set `approved` to true only after checking the mappings. Keep independent controls and original evidence separately. These checks cannot authenticate a reviewer or prove a live export is fresh.
4. Record the CRM map revision and SHA-256 digests of the exact approved map, branch crosswalk and weekly profile bytes. The identity digest covers both sides’ alias and primary association tables. The weekly rules digest covers the revision, stages and both inclusion lists. Inspect the proposed `mapping` object against the independent review copy. Compare it to the retained record before accepting it. This command reads the files and leaves approval with the reviewer.

~~~sh
python -I -B -S connect.py mapping pipeline ../review-copy
~~~

Run `connect.py run pipeline PACKET --strict --save RECEIPT.json` for each new cut. The flag requires a population control. A packet containing the control always runs the check, including during replay. A legacy pipeline packet without it has independent findings only.

#### Investigate a discrepancy

- Inspect the Weekly Close **step** and its population proof alongside the native weekly `decision`. The decision describes the weekly bridge alone. A successful population check leaves any existing weekly hold in place.
- A complete comparison lists each mismatched canonical deal once under `differences`. Use its opaque reference, reasons and CSV record numbers (header is 1) to inspect the original source, staged and current rows. A missing side is null. Equal totals can hide a swap. Use `membership_changes` for the separate previous-to-current explanation.
- For each currency, follow source to staged to current using the two signed deltas. Subtract closed and outside-rule-or-window amounts from current to recover reported value. Disputed figures describe overlapping observations of the same deals. Never add those columns, convert currencies or treat an absent observation as a known zero.
- `unknown_exposure.deals` counts distinct deals with at least one missing observation. If pages, IDs, mapping, source or cutoff cannot be verified, exposure is unbounded, the count is null and the population proof withholds money. A missing required file can stop the route before a receipt exists. Restore the complete evidence and run a fresh review. Treat both INVALID (2) and UNVERIFIED (4) as stops.

## Review the repair, one fact at a time

The paired [case list](../examples/recovery.json) includes standalone slot-release and renewal-terms, plus correction, inbound, terms, pipeline, quality and outbound using the pinned companions. Substitute one of those names for terms. Leave off --brief to receive a machine-readable decision-replay/1 receipt.

~~~sh
python -I -B -S replay.py terms --stage before --brief
python -I -B -S replay.py terms --stage after --brief
~~~

At three minutes the reply reaches expiry. At two minutes the quote becomes reviewable. The separate commission check still holds the whole route. The operator's task key is stable while the evidence fingerprint changes. The same separation matters for renewals. Supplying one contract term resolves the missing input without making an overdue notice timely.

## Reopen approvals after a deal transfer

Run these from the hub with CRM Diff and Approval Graph installed alongside it. Choose a new private file for each saved receipt.

```sh
python -I -B -S ../crm-diff/commercial.py ../crm-diff/examples/commercial --review ../crm-diff/examples/commercial-review.json --save ../event.json --brief
python -I -B -S ../approval-graph/commercial.py ../event.json ../approval-graph/examples/commercial/register.json --save ../impact.json --brief
python -I -B -S ../approval-graph/commercial.py ../event.json ../approval-graph/examples/commercial/register.json --prior ../impact.json --brief
```

This fictional deal changed commercial owner. Coverage, terms and release need review. Credit stays unchanged on the facts it used. The final command returns the same HOLD and no new task keys. The branch correction route remains separate. A transfer of review responsibility never means a commercial owner changed.

## Check buyer evidence and draft claims

[Reply Desk](https://github.com/ai-gtm-co/reply-desk#start-with-the-actual-reply) reads a local message and proposes byte ranges for review. Keep the original message, the separate grant and the exact confirmed receipt. [Sales Claim Checker](https://github.com/samuelgtm/sales-claim-checker#check-a-draft-against-a-buyer-reply) reopens the evidence and combines it with the editorial register. The examples use the same fictional bytes. Neither path can grant permission or send a reply.

## Replay a single repair

The [recovery register](../examples/recovery.json) names the starting evidence, one change and what must remain protected. Choose a row from the table and run each side separately. The first two cases work in a standalone Revenue Skills download. The others use [pinned companions](release.md).

```sh
python -I -B -S replay.py terms --stage before --brief
python -I -B -S replay.py terms --stage after --brief
```

The offer starts at minute seven. Waiting three minutes reaches the exclusive deadline. A two-minute wait leaves a minute to spare. The timing decision moves to REVIEW. The branch approval still needs its own owner, so both commands return HOLD (3).

| Case | Changed evidence | What the operator still has to decide |
| --- | --- | --- |
| `slot-release` | Match the expired hold to its release receipt | Review the freed slot and retain the confirmed booking |
| `renewal-terms` | Restore a missing 30-day notice term | Resolve the late notice and assign upcoming work |
| `terms` | Advance the reply by one minute | Recheck commitments and independent approvals |
| `correction` | Restore a complete approval register | Review territory and commission, preserve credit |
| `inbound` | Add one staffed reviewer | Resolve four unmatched arrivals without resetting clocks |
| `outbound` | Supply valid reading permission at the same cut | Review stale claims and reply restrictions |
| `pipeline` | Recover the missing deal from the original export | Reconcile the separate EUR 75.19 open item |
| `quality` | Correct one verified source key | Resolve the remaining ownership, freshness and permission gaps |

Omit `--brief` for `decision-replay/1`. Compare `evidence_sha256` and `focus_state` at the same `task_key`. Read `state` for the whole review, `tasks` for individual decisions and `remaining` for the unresolved work. A changed evidence digest identifies a different edition. It must never serve as an approval.
