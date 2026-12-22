# Review desk

[Open the desk](../docs/workbench.html#review-economics) · [Contracts](../docs/materials.md) · [SQL model](../warehouse/reviews.sql) · [Saved query patterns](../warehouse/review-recipes.sql)

**Choose an exception. Change one piece of evidence and see what it affects.** The local workbench includes 16 possible states for each of sixteen workflows. Each state comes from the same Python calculation as the commands below. No data is sent anywhere. Use Python 3.11+ from the Skills directory.

| Review | Follow one record | What to watch |
| --- | --- | --- |
| [Research](../docs/workbench.html#review-research) | `A` | Matching domains do not settle which site issued a signal. |
| [Positioning](../docs/workbench.html#review-positioning) | `e-es` | A current label can hide an outdated source. |
| [Enablement](../docs/workbench.html#review-enablement) | `D` | Reader revocation survives the other corrections. |
| [References](../docs/workbench.html#review-references) | `O1` | Fit alone overlooks permission and advocate fatigue. |
| [Workflow economics](../docs/workbench.html#review-economics) | `J2` | A missing repair confirmation, a late shift and elapsed waiting require different responses. |
| [Campaigns](../docs/workbench.html#review-journeys) | `P5` | Someone can belong in an audience and still have to stay in the holdout. |
| [Subscriptions](../docs/workbench.html#review-subscriptions) | `C1` | Two incidents overlap and a second payment has no final status. |
| [Warehouse](../docs/workbench.html#review-backfills) | `D4` | A late refund offsets a sale on a different day. One attempted load is uncertain. |
| [Specialist scheduling](../docs/workbench.html#review-presales) | `C` | A shorter shift, expired price and missing release can all block one slot. |
| [Campaign allocation](../docs/workbench.html#review-placements) | `B` | The recommended pair changes when one contact appears twice. |
| [Renewal concessions](../docs/workbench.html#review-concessions) | `R2` | Two offers offset each other across shared demand scenarios. |
| [Clarifications](../docs/workbench.html#review-clarifications) | `Q6` | A silent reply and a withdrawn permission have different consequences. |

The [planning guide](allocation.md) covers the four allocation cases. Read the top-level `metrics` after reconciliation. Each individual entry in `checks` describes a standalone calculation before cross-checking the other sources.

[Try the four evidence workflows](evidence.md) with editable inputs and seven policy cases each.

## Try a partial repair

```sh
python -I -B -S workflows/desk.py journeys --demo --memo
python -I -B -S workflows/desk.py journeys --demo --replace audience-transition journey-collision --trace P5
python -I -B -S workflows/desk.py journeys --demo --corrected --compare
```

The first wave has no candidates for human review. Resolving membership and timing alone does not make P5 eligible. Its assignment is control. The final variant preserves all four controls and shortlists only P1. The earlier campaign's contribution difference starts between a $110 loss and a $130 gain after spend. A completed control outcome narrows the missing-data range to a $45 difference. Exposure integrity is a separate requirement. The result cannot establish a causal effect.

`--replace` substitutes the named fictional inputs. `--corrected` substitutes all four. No case overwrites a previous one. `--trace` filters the display after checking the entire cut. `--aggregate` omits linked records and scope. It can still contain sensitive totals. Keep reports private.

## Check the other three workflows

```sh
python -I -B -S workflows/desk.py economics --demo --corrected --compare
python -I -B -S workflows/desk.py subscriptions --demo --trace C1
python -I -B -S workflows/desk.py backfills --demo --replace backfill-budget --memo
```

**Workflow economics.** Match request, staffing job and repair ticket by ID. Include all six requests, even unserved demand. A staffed slot is a planning alternative and says nothing about actual service. Count a repair once. A ticket's expected seconds must equal the time ledger. Extra follow-up raises the modeled cost from $23.91 to $24.91. The separate volume model gives three months to payback at planned volume and seven on the downside. The desk withholds both figures until the review checks clear.

**Subscription economics.** Join one subscription to one recurring base, service entitlement and invoice within the selected period. Split multi-invoice arrangements upstream. A rate or credit mismatch blocks the affected invoice. An ambiguous attempt always requires lookup. The corrected C1 base is $450. A $45 applied credit and $310 confirmed cash leave $95 to reconcile. Cohorts use a different grain and never multiply the invoice rows.

**Warehouse repair.** Each business date has an identical ID on the volume check and the restatement. The total row count matches, yet the gross difference is 50 rows. Two different days carry $200 of discrepancies against a zero net change. D3 and D4 bind to named backfill targets. Schema impact and plan eligibility are separate checks. The corrected plan fits 22 minutes and 3,950 example credits. It cannot prove that a repair ran.

## Map approved local exports

```sh
python -I -B -S workflows/desk.py subscriptions --templates subscription-review
python -I -B -S workflows/desk.py subscriptions --read subscription-review/tables --registers subscription-review/registers --memo
```

Use an unused folder. Each subfolder of `tables` contains the data CSVs and a `columns.json` map. Change a header on the right side of the map to match a different export. The corresponding control files are under `registers`. The two folders can live apart. Only fictional templates ship with matching registers. For an independent review, the source steward must establish the expected IDs, scope, cutoff, validity and currency separately. Never derive the list from the data under review. Matching scope labels alone cannot establish provenance.

One desk consumes exactly four input contracts. Use the [playbook register](plays.json) for the order and each linked skill for its rules. Money uses integer minor units of one currency. Dates are ISO calendar dates. All four packets must agree on the cutoff. Missing or extra IDs at a shared grain, changed treatment labels, incompatible cuts and unverified inputs withhold the combined result. A syntactically invalid file or map exits with an error. A valid business hold is a report and can exit successfully.

The [ordered playbook](README.md) stops dependent steps and reports WAIT. The desk deliberately computes all four diagnostic views on controlled snapshots to locate mismatches. A HOLD applies to the full review. REVIEW is an internal handoff only. No result authorizes an external action.

## Which evidence changed the answer?

From the Skills folder, compare two editions of the same cut with [changes.py](changes.py).

```sh
python -I -B -S workflows/changes.py journeys --demo --record P5 --memo
python -I -B -S workflows/changes.py subscriptions --demo --memo
python -I -B -S workflows/desk.py journeys --templates first
python -I -B -S workflows/desk.py journeys --templates second --corrected
python -I -B -S workflows/changes.py journeys --folders first second --warehouse two-cuts.sqlite
```

Choose new folder and database names. Each edition must supply its own four mapped table sets and four separate controls. Confirm the source and purpose of every revision independently. Both editions use the same scope, date, currency, row IDs and economic basis. Use a fresh assessment for another day, a different population, changed treatment assignment, removed suppression or changed dispute. The [field list](changes.py) limits which corrections are comparable. For example, a newly verified payment result can change. Moving that payment to another invoice stops the comparison.

**Try the smallest change.** The workbench and command consider all 16 original or revised input combinations. The command keeps every tie for the fewest changed packets that leaves a record without a linked exception, starting from the original. `[[]]` means it was already clear. `[]` means none works. A packet can contain many changes. A clear record can still be a protected control or a disputed invoice. Other records and whole-batch checks can remain held. Missing proof never justifies changing an input.

- J2 needs both the time and repair records. A staffing change alone helps J3.
- P5 needs audience and assignment evidence, then stays in the holdout. Suppressed P3 stays suppressed.
- C1 needs the rate, credit and payment records together. C3 still has a dispute.
- D4 needs a volume check, restated data and a receipt. The full review also needs the contract check.

**Explain a metric.** The comparison averages each packet's incremental difference over all 24 orders of the four packets. This is a Shapley decomposition of a fixed example. Contributions use exact fractions and add to the reported change. For example, one more person reaches the shortlist. The order and assignment checks each account for half of that difference because both are required. No fractional person enters the audience. A missing value or incompatible intermediate combination withholds the decomposition for that measure. Never substitute zero for a withheld value. The comparison does not identify causal lift or rank the cost of obtaining evidence.

`--record` filters the reported record list after comparing the entire scope. Other fields still describe the full cut. Use `--warehouse` without `--record` to keep both verified editions. The store excludes every hypothetical combination.

## Query the evidence

```sh
python -I -B -S workflows/desk.py subscriptions --demo --corrected --warehouse subscriptions.sqlite
```

Use a new private destination and a Python build with SQLite 3.37+ and serialization enabled. A changed demo stores the original and current edition. A single file review stores its own edition. Use the two-folder comparison above to store both. The six tables and four views preserve measures, owners, linked IDs and issue codes. The store excludes contact attributes, free-form messages and raw input tables. It is unencrypted. See [worked queries](../warehouse/review-recipes.sql) for a single-grain comparison. Do not sum the same population across editions, or count one row once per reason.

For a compact list of commands and more local handoffs, use the [workflow patterns](patterns.md).
