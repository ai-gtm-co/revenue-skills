# Revenue desk

[Team reviews and policies](team.md) · [Workspace guide](workspace.md) · [Example records](../examples/workspace) · [Proposed edits](../examples/desk/edits.csv) · [Commercial assumptions](../examples/desk/assumptions.csv) · [Safe storage](../SECURITY.md)

Use the desk to prepare a forecast call, review a proposed CRM change and decide which opportunity gets the next available slot. It works from approved exports. Open the generated HTML in a browser. The page needs no server, installation or network connection.

For the next operator, [compare closes and prepare a private handoff](#hand-off-a-close). The read-only close desk puts the oldest observed hold first.

## Hand off a close

**Receiving a handoff.** Open the HTML file locally. Check the seller or team label, current close and as-of time. Start with **Oldest open hold**. Read the current owner, deadline type and source together. Use the record ID and logical row to locate the approved export for that cutoff. Expand **Proposal ID** to match the decision register. Review any coverage warning before relying on the list. Nothing here authorizes an edit or contact.

**Rehearse three fictional Fridays.** From the full Revenue Skills folder, use a new private location outside Git. The first command builds checked workspaces and team decision books from the [fictional exports and edit lists](../examples/close-desk). The remaining commands write new HTML files and intentionally exit 3. The agenda also prints private JSON.

~~~sh
python -I -B -S checks/check_close_desk.py --example ../practice
python -I -B -S gtm.py dashboard --handoff ../practice/cuts.json --out ../practice/team.html
python -I -B -S review_queue.py --handoff ../practice/cuts.json --slots 2 --html ../practice/meeting.html
python -I -B -S gtm.py dashboard --handoff ../practice/cuts.json --owner S-ALDER --out ../practice/alder.html
python -I -B -S review_queue.py --handoff ../practice/cuts.json --owner S-BIRCH --html ../practice/birch.html
~~~

On January 22, **D-HARBOR** still has a proposed close date change based on an old value. S-ALDER took it over from S-BIRCH. It has been held for 14 full days across the three observations. The next step is due January 25. Check [deals.csv, row 4](../examples/close-desk/22/deals.csv) against the [current edit list](../examples/close-desk/current.csv). D-PINE reopened, D-QUARTZ has a new hold, and D-TIDE cleared its mismatch. D-GLASS is missing. Reconcile that gap separately.

**Preparing a real handoff.** Keep one [workspace](workspace.md) per close. Set an explicit offset with `--at` when building each one. Keep original exports, edit lists, scope, mapping, policy and ID namespace consistent. Use the [team decisions command](team.md#carry-decisions-into-the-next-review) with the same scope and the preceding book. Keep the final book for each cutoff. Copy the [index format](../examples/close-desk/cuts.json) into approved storage and supply one to 25 cuts in oldest-first order.

- Set `workspace` to a frozen workspace directory. Set `changes` to that cut's original edit list if it had one. Paths are relative to the index, inside its directory tree. Leave out unused fields.
- Include `decisions` for every cut to check the team book, workspace binding, proposal revisions and shared decision history. Without books the desk recomputes proposals from the supplied files. It cannot verify that an edit list is the original or report operator decisions in this mode.
- The cutoff is the default as-of time. For decisions recorded later, include an explicit `"as_of": "2027-01-22T18:00:00-06:00"` in that cut. It must cover the decisions and precede the next cutoff. A single cut gives a first observation with no comparison.
- Generate a fresh file for each recipient. Use the exact current seller ID with `--owner`. Only that seller's current proposals enter the handoff HTML and agenda JSON. Transfers retain a flag and observed age. Former owners, missing rows, free-form edit reasons, related records, links and team snapshots stay out. Custom filenames appear as table labels. Use the record ID and logical row within that table. Keep the full team desk, evidence and index private. The files have no built-in access control.

**Reading changes.** The comparison uses the existing proposal ID. Owner changes and sorting rows preserve it. A different requested value or task due date can create a separate proposal. Ages count full elapsed 24-hour periods since the first consecutive observed hold. A break resets the clock. An absent held proposal stays in the team evidence list until it returns. The desk cannot infer what happened between observations. Book status describes a review decision. A revised proposal can have book status REOPENED while its underlying check remains held or has cleared.

Deadlines use recorded due times, next steps or deal close dates as labeled. A deal milestone gives context and does not set an approval deadline. Unavailable dates stay unavailable. Row numbers count the header as row 1 in the mapped table. Check the original record ID when a source uses a title block or multiline fields.

Exit 0 means ready for review. Exit 3 preserves holds, missing evidence, coverage warnings or blocks on reusing completed and rejected proposals. Exit 2 means the inputs or destination failed validation. Restore the original files and choose a new output. A successful replay cannot establish live freshness, authenticate a decision or prove that the supplied cuts cover the whole population.

## Try a complete review

Run from a full Revenue Skills checkout using Python 3.12 or newer. Keep the output in a private folder outside repositories. Choose a new destination on every run.

~~~sh
python -I -B -S gtm.py dashboard --demo --out ../desk.html
~~~

The fictional example deliberately returns `HOLD` and exits 3. The HTML is ready. Open it and try the following.

1. Switch from USD to EUR. The totals, history and stage breakdown track the chosen currency. The worklist retains every currency. Select an owner to narrow the records.
2. Open **Pipeline** and select D11. Its stage, amount and close date changed. A deal that left the view needs reconciliation before you count it as lost.
3. Click **Review 2 held proposals**. One contact is restricted. Another opportunity's close date differs from the edit's expected value. Neither can be selected.
4. Open **Impact** and compare D11 with D13. The first slot is worth an estimated **$366 more** on D11 under the supplied assumptions. Click a row to inspect the margin, probability estimates, costs and alternative.
5. Open **Reviews** to see which files each of the ten tools still needs.

On a phone, select a row to open its detail and use **Back to list** to return. On a keyboard, press Escape from the detail panel. A selection persists across filters for this session. Reloading the page clears it.

## Build a desk for your team

Use [the workspace command](workspace.md#bring-your-exports) to freeze one cut per review date. Start with the current workspace alone. Add up to 24 earlier workspaces with `--prior` and optional decision inputs.

~~~sh
python -I -B -S gtm.py dashboard ../today --out ../team.html
python -I -B -S gtm.py dashboard ../today --prior ../last-week --assumptions ../assumptions.csv --changes ../edits.csv --slots 2 --out ../review.html
~~~

Use the same ID namespace, population, currency definitions and business scope across cuts. Compare the cutoff dates. An owner transfer, partial export or redefined stage can move the visible total. The chart sums priced open deals per currency. Unpriced rows are counted separately. [Weekly Close](https://github.com/ai-gtm-co/weekly-close) handles the controlled movement reconciliation.

Specify `--owner R17` at generation time to limit the review to that owner. Filter controls in a team HTML file only change the view. The file contains the records needed for every filter, including sensitive values and source references. File availability remains workspace-wide. Access controls and distribution belong to the operator.

## Run the connected tools

Prepare the mapped inputs with [a reviewed workspace plan](workspace.md#review-a-mapping-and-prepare-the-next-cut). Install the [pinned tools](routes.md) in sibling folders. The checks run locally. Missing files and unverified tools remain visible.

~~~sh
python -I -B -S gtm.py run-all ../today --out ../checks
python -I -B -S gtm.py dashboard ../today --run ../checks --out ../reviewed.html
~~~

The Reviews tab shows each result, reviewer and next action. The private `run.json` retains the full native receipts. Pass `--exports ../exports` to reuse unchanged native inputs from the original folder. Generated tables still need `--prepare`. The quote clock requires `--deal-at` and the permission clock requires `--claim-at`. Use the actual values at your cut. To require specific reviews, repeat `--only TOOL`. Tools without any matching inputs are otherwise marked `NOT_APPLICABLE`. An empty run cannot pass. An unverified run exits 4. A digest binds each run to one workspace. It cannot authenticate an operator.

## From a decision to a draft

Use **Proposals** to inspect before and after values and source evidence. The worklist can also select a related internal task. **Save selection** downloads a JSON file containing the cut, proposal IDs and revisions. Store it privately. You can remove items before saving.

~~~sh
python -I -B -S gtm.py proposals ../today --changes ../edits.csv --out ../all-drafts
python -I -B -S gtm.py proposals ../fresh-cut --changes ../edits.csv --selection ../desk-selection.json --out ../selected-drafts
~~~

For the second command, use the same scope, options and reviewed change list, and a workspace as recent as the selection. Any missing, changed or held selection stops the entire export. Run a new desk to reconsider the changed records. The checks bind each selection to its proposal and projected evidence. Recheck live permissions and record versions separately. Local revision checks cannot authenticate an approver or detect changes absent from the export.

| Output | Contents |
| --- | --- |
| `tasks.csv` | Internal review tasks with seller, deadline where available, reason, source and stable proposal key. |
| `crm-changes.csv` | Requested owner, next-step or close-date edits with the old, expected and proposed values. |
| `suppressions.csv` | Recorded contact and lead restrictions to reconcile with active audiences. No automatic removal of restrictions. |
| `approval-requests.csv` | Linked Deal Desk options and Approval Graph references requiring human review. |
| `holds.csv` | Blocked proposals and the reason each was withheld. |
| `review.json` | Full draft evidence, revisions, counts and review state. |

The optional edits file has `deal_id,field,expected,proposed,reason` in that order. Supported fields are `close_date`, `next_step_date` and `owner`. Supply the exact current value, a new ISO date or stable owner ID, and a short reason. Missing current values, stale expectations, closed deals, past dates and contact restrictions hold the change. A workspace with unresolved coverage issues holds all drafts. Unknown or duplicate edit keys stop processing.

Review IDs, owners, contact permissions and field mappings before adapting a CSV for any downstream system. Use `proposal_id` for deduplication and `revision` to detect a changed draft. The files grant no authority. No command imports a task, books a meeting, changes a field, sends a message or approves terms.

## Compare the cost of waiting

~~~sh
python -I -B -S gtm.py impact ../today --assumptions ../assumptions.csv --slots 1 --out ../impact.json
~~~

Use [the scenario template](../examples/desk/assumptions.csv). Enter one row per deal. Use percentages on a 0–100 scale and action costs in major currency units. Both probabilities must describe the same commercial outcome and observation window under two timing policies. Use a common delay horizon for competing deals. Confidence is a reviewer label. The `basis` field is an opaque reference to the supporting evidence.

| Fictional D11 | Act now | Wait seven days |
| --- | ---: | ---: |
| Deal value × gross margin | $24,500 × 70% | $24,500 × 70% |
| Estimated win probability | 60% | 48% |
| Action cost | $360 | $120 |
| Expected contribution | **$9,930** | **$8,112** |

Expected contribution equals deal value × gross margin × win probability minus the cost of that action. The model rounds each alternative to currency precision, then subtracts waiting from acting. D11's modeled advantage is **$1,818**. D13's is **$1,452**. With one USD slot, choosing D11 instead of D13 improves modeled contribution by **$366**. The break-even lift is the extra action cost divided by gross contribution at a win, expressed in percentage points.

Each eligible deal consumes one review slot. Capacity is independent per currency. A mixed-currency team sharing one pool needs an approved comparison basis before allocating capacity across pools. View filters preserve the original ranking. Regenerate with `--owner` to allocate within a seller's book. Ties at the last slot, restricted contacts, missing assumptions and unpriced deals remain on hold. Waiting is preferred when acting has no positive advantage and waiting is viable. The result depends on the assumptions and cannot establish causal lift.

## Reproduce the example with separate commands

~~~sh
python -I -B -S gtm.py workspace examples/workspace --at 2026-12-01T08:00:00-06:00 --out ../today
python -I -B -S gtm.py workspace examples/desk/earlier --at 2026-11-24T08:00:00-06:00 --out ../last-week
python -I -B -S gtm.py dashboard ../today --prior ../last-week --assumptions examples/desk/assumptions.csv --changes examples/desk/edits.csv --out ../review.html
python -I -B -S gtm.py proposals ../today --changes examples/desk/edits.csv --out ../proposal-review
~~~

Expect seven tasks, one CRM edit, one suppression check, two approval requests and two holds. A review exits 0, invalid input exits 2 and a hold exits 3. When a hold produces a file, inspect the reasons before continuing.
