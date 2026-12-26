# Rehearse four Friday closes

Compare a spreadsheet rule with [the frozen population review](https://github.com/ai-gtm-co/revenue-skills/commit/46e29aac38ef2bedfa2db571bf15c9478e1be50c) on the same local records. The [field protocol](field-review.md) governs selection and scoring. This rehearsal uses fictional records, scripted verdicts, corrections, handoffs and times. Adoption is untested. No desk observations enter the comparison.

## Run the example

Use Python 3.12, Git with that commit already available locally, and the three [pinned pipeline companions](../tools/routes.lock.json). Run from Revenue Skills. Choose a new folder under an existing private parent outside Git. Protect the temporary directory as well. For flat sibling tools replace `../..` with `..`.

~~~sh
python -I -B -S four_fridays.py demo ../private/four --tools-dir ../..
python -I -B -S four_fridays.py score ../private/four --tools-dir ../..
python -I -B -S checks/check_four_fridays.py --tools-dir ../..
~~~

The first command writes `results.json` and prints the same JSON. The second replays all four reviews without editing the originals. It regenerates the fictional verdicts and evidence in temporary storage and checks both files byte for byte. Even a valid change to a verdict or time invalidates the demo. Exit 0 means preparation or scoring completed. A close can still be on HOLD. Exit 2 with INVALID withholds the comparison. Check all four original packets, plans and verdicts before retrying.

The runner extracts the required Build 29 files from local Git into temporary storage, verifies the companion bytes against that lock and runs the original strict pipeline and `ops.py pilot`. Each packet contains a standalone [Weekly Close](https://github.com/ai-gtm-co/weekly-close/blob/main/docs/friday.md) and two CRM exports. Adjacent weeks must share exact closing and opening bytes. The scope, reporting rules, column mappings and window stay fixed. Forecast Backtest retains its separate decision.

| Friday at noon UTC | Scenario | Check |
| --- | --- | --- |
| 2027-02-12 | opening-check | A one-cent discrepancy and an out-of-window amount produce opposite flags. |
| 2027-02-19 | missing-row | One weekly ID is absent. Keep the CRM record in the review and exposure unknown. |
| 2027-02-26 | row-return | The ID returns. The second fictional operator records assistance. |
| 2027-03-05 | final-handoff | Repeat with a separate handoff observation and the same rules. |

The fictional spreadsheet flags a missing weekly row, an absolute difference of at least 100 hundredths against the staged amount, or a close date outside the quarter. [The calculation](../workflows/friday_fixture.py) evaluates the CSV inputs directly. The proposed method flags the frozen review’s per-deal population differences. Independent route holds never become deal flags.

To check the spreadsheet rule on a private copy, join the staged export to weekly closing rows by ID. Put the staged amount in B, weekly hundredths in C and weekly close date in D. Leave C blank for a missing match. With numeric amounts and spreadsheet dates, the flag in row 2 is `=--OR(ISBLANK(C2),ABS(ROUND(B2*100,0)-C2)>=100,D2<DATE(2027,1,1),D2>DATE(2027,3,31))`. All fictional staged amounts have two decimal places.

The denominator includes every canonical ID seen in source, staged or current. Include every disagreement and every material row (weekly amount at least 1,000,000 hundredths in its own currency, or missing weekly row). Take one seeded additional case each from the remaining both-flagged and neither-flagged groups. Expect 21 selections across 36 deal observations, eight disagreements, five material observations and four unsure verdicts. Repeat appearances count separately. Check closed and outside-rule amounts by currency per cut. Never add across currencies or treat unknown exposure as zero.

## Keep review separate

Each dated folder retains `packet/`, `receipt.json`, `spreadsheet.csv`, `candidates.csv` and `lookup.csv` for the coordinator. Give the reviewer only **blind.csv** and authorized evidence indexed by its opaque case IDs. Save the completed copy as `verdicts.csv`. Keep each ID and cut digest exactly once. Use `issue`, `clear` or `unsure`. Keep the blank original.

The private `evidence.json` example shows the required shape. For each selected ID record a proof or evidence-request reference, a reason and either a distinct correction reference for a confirmed issue or null. Reasons are `amount`, `precision`, `currency`, `stage`, `window`, `membership`, `identity`, `missing-proof`, `approved-change` and `other`. Uncorrected confirmed issues and unsure verdicts are separate counts. Corrections never rewrite the frozen exports.

Record first-answer seconds and total minutes for the same task and cut for both methods. Record completion, assistance, input edits and other-system exceptions for each handoff. The second operator covers the last two Fridays. Edited inputs invalidate the comparison. The score includes reviewed cases only. After all four scores, diagnosis ranks false alarms and sampled misses by affected Fridays, then case count and stable alphabetical ties. Investigate against source evidence before any separate change. No change is applied.

## Separately approved evidence

Only use an independently authorized private collection. Never relabel the example. The commands cannot authenticate consent, evidence, reviewer independence or actual work. Keep the authorization, independent source records, original spreadsheet procedure and retention agreement under the team's controls.

1. Before inspecting results, use the generated `plan.json` layout for a new plan. Set `fictional` to false, register four distinct role IDs, four distinct seeds, the spreadsheet procedure ID, task, threshold, sample size, workspace and scope. Preserve the dates and clocks above.
2. Supply four independently controlled strict [pipeline packets](routes.md#prove-which-deals-the-close-covers) in `DATE/packet/` with canonical Weekly Close headers and `synthetic` false. Supply `DATE/spreadsheet.csv` with `deal_id,cutoff,snapshot_sha256,flag` for each canonical ID at that cut, including zero flags. Use ISO UTC timestamps ending in `T12:00:00Z`. The snapshot digest is SHA-256 of the route receipt's `inputs` object serialized with Python `json.dumps(inputs, sort_keys=True, separators=(",", ":")).encode()`. Preserve the exact input bytes.
3. Outside the collection supply a separate JSON approval record with `approved` true, matching `scope`, opaque references `consent`, `retention` and `independent_review`, the exact file digest `plan_sha256` and a `spreadsheet_sha256` object mapping each date to that CSV's SHA-256. Use lowercase hex digests. An approval document alone grants no authority.
4. Prepare blank sheets with the original approval. Obtain the completed verdicts and evidence for each Friday.

~~~sh
python -I -B -S four_fridays.py prepare ../private/study --approval ../private/approval.json --tools-dir ../..
~~~

### Protect the completed review

At handoff, have a separate custodian hash each original completed file before it enters the scoring collection. Use SHA-256 on the exact bytes, for example `hashlib.sha256(path.read_bytes()).hexdigest()` with a Python `Path`. Preserve the original encoding and line endings. In a new private `completed.json`, use each of the four ISO dates as a key. Each value must have exactly the two file names and their lowercase hex digests, as in this single-date excerpt.

~~~json
{
  "2027-02-12": {
    "verdicts.csv": "<digest of original completed verdicts>",
    "evidence.json": "<digest of original completed evidence>"
  }
}
~~~

Keep this reference outside the collection, separate from the pre-review approval. Protect it from edits by the scorer and retain the custodian's originals under the agreed policy. Never add these later hashes to the plan or approval, which determine the case IDs. For a missing or mismatched reference, recover the originals from the custodian. Recomputing it from the collection under review defeats the check.

~~~sh
python -I -B -S four_fridays.py score ../private/study --approval ../private/approval.json --reference ../custodian/completed.json --tools-dir ../..
~~~

The reference checks byte agreement only. It cannot establish who supplied the files or whether the review was independent. Store stdout privately. No live action, sign-off or claim of improvement follows from a score.
