# Import two CRM cuts without guessing what a stage means

Use this from the pipeline bridge skill directory with Python 3.11 or later. The example is small enough to inspect in a spreadsheet. Keep working copies, controls and outputs in a private folder outside the repository. In these commands `PRIVATE` stands for an existing absolute directory.

## Rehearse a Friday close

```sh
python -I -B -S scripts/prepare.py --source examples/weekly/exports --map examples/weekly/map.json --control examples/weekly/steward.json --out PRIVATE/first
```

A completed hold exits 3. Every bridge amount and queue change is an integer in hundredths of the named currency. For example, 45050 means CAD 450.50 on a CAD row. In [the current export](../examples/weekly/exports/current.csv), Q-15 appeared with USD 5,500 while E-9 disappeared with EUR 75.19. Sales operations owns both identity checks until the evidence is reviewed. Keep each currency separate. The example's independent register contains creation evidence for Q-15. The review queue intentionally shows both raw changes. Inspect proof before closing either one.

The [previous export](../examples/weekly/exports/previous.csv) includes a stage outside the original definition. This bridge counts all open stages for the chosen window. A manager can also measure just the included stages in [the close policy](../examples/weekly/exports/policy.json). Under that opening rule, the USD movement is 4,122.99. Under the new rule applied to both cuts it is 4,923.00. Comparing different definitions reports 5,922.99. A same-rule comparison answers the operating question.

## Map an unfamiliar file

Choose the template from a header row before mapping stages. The current branch uses file shapes as arguments. If your command came from the 0.3.0 archive, replace its old template argument using this table. Existing map files keep their format.

| Export headings | Template argument |
| --- | --- |
| `Id`, `StageName`, `CurrencyIsoCode`, `CloseDate` | `object-fields` |
| `Record ID`, `Deal stage`, `Currency`, `Close date` | `record-labels` |

1. Export two complete snapshots, including closed, out-of-quarter and newly created rows. Keep immutable raw copies with the steward. Provide only pseudonymous IDs and permitted columns. Map both sides to stable account-independent deal keys. A collision stops the import.
2. Run `python -I -B -S scripts/prepare.py --template object-fields --out PRIVATE/map.json` or substitute `record-labels`. Inspect [the confirmed map](../examples/weekly/map.json). Edit each heading, raw stage label, normalized stage, grouping mark, decimal mark, stable-ID alias and time rule. Set `confirmed` to true only after checking the values. Record a new revision for each change. Save the same map for the next compatible export.
3. Use `calendar-date` for YYYY-MM-DD close dates or `utc-date` for ISO timestamps carrying an offset. The latter takes the UTC calendar day. A timestamp near midnight can land on another day. Use a controlled upstream conversion for a local business date. Use nonnegative values up to 99,999,999.99 with at most two decimals. Keep USD, EUR, GBP and CAD in separate balances. There is no exchange-rate assumption.
4. Put `previous.csv`, `current.csv` and `policy.json` in one input directory. Set the UTC cuts, inclusive close-date interval, source revision, edition, scope, unresolved owner and due time. Declare every mapped stage, even won and lost. Use `old` and `new` for the two inclusion rules. Mark outside cases with `synthetic` false. Use nonidentifying keys up to 80 characters, beginning with a letter or digit and continuing with letters, digits, dot, underscore or hyphen.
5. A different steward supplies [the control](../examples/weekly/steward.json) from a separate report of the population. Match scope, edition, cut times, page counts and the complete set of keys in each cut. A steward name or matching file hash cannot authenticate the source. Preserve permitted event references and later decisions separately from the operator's stage mapping.
6. Run the first command with the new paths and an unused output folder. Keep the `normalized_digest` independently. The output includes canonical CSVs, policy, controls and a private `handoff.json` containing the bridge, exceptions, map revision and fingerprints. Keep those files together. The script never updates the source.

## Respond to a failure

| Result | Operator action |
| --- | --- |
| 0 REVIEW | Check the stage definition and sign-off requirements. The throwaway demo and draft creation also exit 0. Read the printed state. |
| 2 INVALID | Follow the side, data record number and field in the message. For an unknown stage, correct the map with the owner. For a duplicate, resolve the identity. |
| 3 HOLD | Inspect the generated folder. Verify membership events and carry any unresolved amount with the original deadline. |
| 4 UNVERIFIED | Reconcile missing pages or mismatched IDs against the separate register. No usable cut is produced. |
| 5 UNAVAILABLE | Check file access and the destination parent. Never reuse a partial folder. |

An optional Fieldwork close reads that folder with `python -B -m cases.weekly.close --folder PRIVATE/first --db PRIVATE/book.sqlite --expected DIGEST` from the Fieldwork root. It rechecks the normalized rows, evidence, stage rules and prior close. It can classify Q-15 as created while leaving E-9 open. For standalone work the queue, deadline and bridge in `handoff.json` are sufficient for a human review. Never convert a disappearance into a won or lost event by assumption.
