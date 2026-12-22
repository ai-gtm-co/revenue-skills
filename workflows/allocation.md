# When one good choice blocks another

[Open the review desk](../docs/workbench.html#review-presales) · [Editable inputs](patterns.md) · [Source contracts](../docs/materials.md) · [Planning model](../warehouse/scenarios.sql)

Use Python 3.11 or later from the Skills directory. Start with a decision and one record. In the workbench choose **All corrections** to compare planning assumptions. The examples use fictional USD cents. REVIEW means a human still needs to decide. No command reserves a person, contacts a buyer, spends money or issues a discount.

## 1 · Two demos want the same specialist

```sh
python -I -B -S workflows/desk.py presales --demo --trace C
python -I -B -S workflows/changes.py presales --demo --record C --memo
python -I -B -S workflows/tradeoffs.py presales --demo --memo
```

A can take S1 for $1,000 or S2 for $1,000.01. B can take S1 for $100.01 or S2 for $384.01. Choosing A2 first costs $283.99 across the pair. The same loss applies if the manager insists on keeping both earlier approvals after checking their revisions. The complete assignment includes a decline branch and counts value ties before any tie-break.

C needs three independent repairs. S3 must open five minutes sooner, its prior attempt needs a confirmed release, and its price must be current. Try `--replace demo-fit slot-obligations demo-margin` with the first command. C is ready for review but A's previous approval still needs evidence. D remains booked throughout. Committed work stays outside flexible value.

Close S1 in the checked example. A can switch to S2 but B loses its place. Closing S3 has a different cost. Compare the exact choices before treating two windows as interchangeable. The clock, cost and matching exports must agree on request, slot, service duration and contribution.

## 2 · Marketing has one budget and one audience

```sh
python -I -B -S workflows/desk.py placements --demo --corrected --trace B
python -I -B -S workflows/tradeoffs.py placements --demo --memo
```

B plus C looks best on package economics alone. Both need P3’s one remaining contact. A plus D fits the $1,000 ceiling and reaches three people in four touches. Its modeled net of $1,510 is $60 below the budget-only result. The proposed comparison stays null because B and C cannot run together. P1 can receive two contacts. Deduplicating reach alone would miss this distinction.

The next better feasible set costs $1,100. Inspect both $1,099.99 and $1,100. Lowering the budget below the submitted B and C spend flags the old proposal as unaffordable. Alternative selections remain conditional. The ceiling is a limit, never a target. Inputs assume additive contributions after fulfillment and before package costs. Account for overlap when setting those assumptions. These examples cannot establish incremental lift.

## 3 · Which two renewals get a concession?

```sh
python -I -B -S workflows/desk.py concessions --demo --corrected --trace R2
python -I -B -S workflows/tradeoffs.py concessions --demo --memo
```

The two demand scenarios apply to the whole cohort. At a 75% weight on A, the highest weighted gain comes from R1 with R3. Its weaker outcome is $80. Pair R1 with R2 instead and the gain is $430 under either assumption. That costs $122.50 of modeled mean while raising the lower outcome by $350. Changing the weight to 50% brings both policies to the same pair.

Change the outcome of R2 alone using **If R2 churns**. The standard cohort stays at $8,000 and open exposure becomes $6,000. R3 and R4 now protect $290 in each scenario. R1 and R3 still have the highest weighted mean. This single lost account caps gross retention at 75% on this example. The simulated change never replaces the original observation.

The top-level `metrics` and `trace` show the linked result after reconciliation. Each `checks` entry is a standalone diagnostic before the join. In this example the standalone portfolio still sees the four supplied offers. Only the linked result excludes R2.

Use a separate line for the full face value of concessions under the budget. The $400 face limit differs from the probability-weighted discounts. The mean policy expects $307.50 of discounts and the protected policy $290, falling to $270 for that policy if R2 churns. The calculation weights each offer’s discount by its acceptance in both states, sums and rounds once. Discounted contribution already includes the concession. Subtracting it again would double-count it. Only open contracts with matching price, evidence and scenario rows can enter either plan. The forecast’s gross-retention range has a separate denominator. It stays unavailable while the expiring book disagrees.

## 4 · Does a paid clarification improve the decision?

```sh
python -I -B -S workflows/desk.py clarifications --demo --corrected --trace Q6
python -I -B -S workflows/tradeoffs.py clarifications --demo --memo
```

Read the immediate value, assumed mean, minimum and silence together. The fee is charged once on every question branch.

| Case | Result with all evidence | Why |
| --- | --- | --- |
| Q6 | Review premium terms internally | $1,300 mean, $1,050 floor and $1,100 immediate. A reviewed yes survives. |
| Q10 | Keep the fallback | An answer at 12 loses the standard option. Silence yields −$50. |
| Q12 | Decline | Even the premium window closes on arrival. No option meets the minimum. |
| QF, QT, QU | Keep the fallback | Protected minimum, exact break-even and unspecified weights each prevent a paid question. |
| QN, QX | Do not use the answer | The right is denied at use or withdrawn exactly at reply. |
| QS | Review standard terms | A checked silence leaves only the still-open standard offer. |

The outcomes are hypothetical branches. The planning tool changes the protected minimum or removes all weights without changing evidence or retiming a reply. Neither a score nor a matching outcome supplies permission.

## Use your own approved local extracts

```sh
python -I -B -S workflows/desk.py placements --templates media --corrected
python -I -B -S workflows/desk.py placements --read media/tables --registers media/registers --memo
python -I -B -S workflows/tradeoffs.py placements --read media/tables --registers media/registers --warehouse media.sqlite
```

Replace `placements` with any of the four workflow names. Use fresh output names. The templates include matching *fictional* registers. For a new export, map the headers in `columns.json` and obtain independent controls at the same scope, date and currency. Never generate the expected IDs from the data being checked. Use stable pseudonymous IDs. Keep inputs immutable and inspect the [per-skill contracts](../docs/materials.md) for limits.

`desk.py` reconciles the current packets, `changes.py` compares two editions of the same evidence, and `tradeoffs.py` varies one assumption after reconciliation. An unverified or held baseline produces no planning scenarios. The optional [SQLite store](../warehouse/scenarios.sql) contains selected IDs, changes and measures. Treat those IDs as private. [Example queries](../warehouse/scenario-recipes.sql) preserve metric grain and missing values.

Use the full comparison within the documented small limits. If a plan differs from the complete calculation, hold the review and reconcile the candidate set, units, authority, clocks and fixed commitments. No shortcut, speed estimate or field-performance claim follows from these examples.
