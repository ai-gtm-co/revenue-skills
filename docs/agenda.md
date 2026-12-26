# Turn saved checks into a review agenda

An export owner promised five reports. Four arrived. Someone forwarded one twice. Counting files says the pack is complete. Comparing workflow names with the agreed agenda exposes the missing forecast review.

[Read the fictional agenda](../Agenda.html) · [See the JSON](example-agenda.json) · [Inspect the expected checks](../workflows/review-index.json)

For a meeting about [changes since the last close](desk.md#hand-off-a-close), use the same private cut index as the desk.

~~~sh
python -I -B -S review_queue.py --handoff ../practice/cuts.json --owner S-ALDER --slots 1 --html ../practice/alder-agenda.html
~~~

Open the HTML locally. The oldest observed hold gets the first available slot. Missing holds on the team agenda and other current work follow. A capacity of zero leaves all work visible outside the slots. The command also prints the scoped `close-handoff/1` JSON. Keep both outputs private. Omit `--owner` only for the full team. Use the receipt workflow below separately for cross-project checks.

## Rehearse a meeting

Run from the extracted Revenue Skills folder with Python 3.12. This example intentionally exits 4.

~~~sh
python -I -B -S review_queue.py --example --slots 3
~~~

Three teams have holds. The commercial case is ready for human review. The forecast comparison is absent. The first slot belongs to the missing evidence, followed by the first two holds in the agreed order. Two topics still need owners outside the meeting.

## Bring one decision

Create a new folder with fictional CSVs. The first run exits 3 and saves the resulting hold. The second command lists a missing Weekly Close report and exits 4.

~~~sh
python -I -B -S handoff.py --init ../quality-input
python -I -B -S handoff.py --folder ../quality-input --save ../quality.json
python -I -B -S review_queue.py --expect revenue-skills weekly-close --files ../quality.json --slots 1 --html ../meeting.html
~~~

Open the new HTML file locally. It contains standard discussion questions, role names and states. It leaves out amounts, receipt filenames, IDs, free text and fingerprints. The original decision still contains commercial information. Keep both files private. Reusing the destination fails.

## Run a real meeting

1. Agree on the checks, reporting period, cutoffs and business scope before accepting any file. Put the highest priority check first in each group. If the evidence belongs to different periods or segments, create separate agendas.
2. Run each project's folder command with its required controls and append `--save` and a new private JSON path. Use files from an authorized location. The agenda does not search folders, follow URLs or run code from another project.
3. Supply workflow names after `--expect` and paths after `--files`. Choose from 0 to 16 discussion slots. One slot means one topic. The tool cannot infer reviewer workload from file size or revenue.
4. Open the original local result with the responsible owner. Record the decision, outstanding evidence, deadline and next review date in the team's own system. Keep suppressed contacts suppressed, including when another check passes.

If Weekly Close supplied a decision in its listed edition for the same period, combine the two.

~~~sh
python -I -B -S review_queue.py --expect weekly-close revenue-skills --files ../weekly.json ../quality.json --slots 2 --html ../close-meeting.html
~~~

## Interpret the queue

| First applicable condition | Outcome | Action |
| --- | --- | --- |
| Bad file, extra check, wrong workflow edition or different receipts for one workflow | Exit 2 | Stop. Select the intended cut explicitly and rerun. |
| Missing, invalid or unverified evidence | Exit 4 | Reacquire the missing evidence. Keep every other hold visible. |
| At least one hold | Exit 3 | Keep the restriction in force. Review blocked items first. |
| Every check ready for review | Exit 0 | Ask each owner to review the evidence. Nothing has been approved. |

The program checks each workflow against its listed edition and verifies the envelope, scope labels and expected fact names. It trusts the origin and substance of a supplied receipt. It does not authenticate evidence, reconcile periods or recalculate results. A folder derived from a fictional template also has supplied mode. Verify the actual inputs yourself. Two equal receipts count once. Distinct files for one workflow require separate runs. Up to 64 files of 256 KiB each are accepted.

A site dispute can appear in a migration review, assignment backlog and commission recheck. Adding the three amounts would count the same deal more than once. This agenda deliberately makes no monetary aggregation. Keep currency and account-level reconciliation in the source tool.
