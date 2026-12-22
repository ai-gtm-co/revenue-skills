# What was knowable at the cutoff?

A review can look correct in today's export and still use information unavailable at the decision. Use these four [interactive reviews](../docs/workbench.html#review-intake) to move the cutoff or policy while keeping the source evidence intact.

Choose a record, then **All corrections**. Change one assumption near a boundary. The workbench uses fictional precomputed decisions and never reads a live feed. Each example also has four independent CSV inputs, four separate registers, a linked calculation, a record trace and a planning comparison.

## 1. Inbound response coverage

[Try the queue](../docs/workbench.html#review-intake) · [Receipt](../skills/gtm-receipt-lag/references/input.md) · [Clock](../skills/gtm-business-clock/references/input.md) · [Ownership](../skills/gtm-owner-acceptance/references/input.md) · [Schedule](../skills/gtm-deadline-queue/references/input.md)

**Decision.** The team has one reviewer and twelve staffed minutes. Which requests can fit before their own deadlines? The roster uses one shared service calendar. Normalize local shifts to UTC first, removing breaks and resolving daylight changes. This is a single lane of already available work. It cannot schedule several territories with different local timetables at once.

| Request | What the corrected evidence shows | Result |
| --- | --- | --- |
| A | Intake took 17 minutes. One open routing offer. Twelve minutes of work for eleven points. | Wait with the prior owner. |
| B | Seven minutes of work and exactly seven left. An acceptance exists but the team learns of it at 605. | Start with the prior owner at 600. |
| C | Five minutes of work, twelve remaining. Transfer verified at 590. | Prepare second. Finish at the deadline. |
| D | Ten minutes of work for ten points. | Reconsider when only eleven minutes are available. |
| E | Suppressed despite a priority score of 100. | Exclude. |
| F | First receipt at 601, one minute after the decision. | Keep out of the plan. |

The isolated scheduling skill assumes the submitted list is ready. Only the linked calculation checks actual visibility, ownership and staffed deadlines, then solves the queue again. B and C cover fourteen points. The schedule maximizes points and breaks ties by coverage, time used and stable order. It authorizes no contact.

```sh
python -I -B -S workflows/desk.py intake --demo --corrected --trace B
python -I -B -S workflows/tradeoffs.py intake --demo --memo
```

## 2. Conversion adjustments

[Try the ledger](../docs/workbench.html#review-adjustments) · [Event identity](../skills/gtm-conversion-receipts/references/input.md) · [Touch](../skills/gtm-touch-window/references/input.md) · [History](../skills/gtm-conversion-revisions/references/input.md) · [Closed report](../skills/gtm-report-reopening/references/input.md)

Count one event per producer and event ID. A repeated delivery must match the original payload. Use a separate revision ledger for a corrected amount. A touch qualifies only when known by the frozen evidence cutoff with the right subject and allowed purpose.

| Order | At close | At review | Interpretation |
| --- | ---: | ---: | --- |
| A | 9,000 | 7,500 | The original 10,000 had already been restated once at close. Apply a difference of −1,500. |
| B | 7,000 | 0 | Retract the order and remove one conversion. |
| C | 12,000 | 12,200 | Record +200 below the review floor of 500. |
| D | 4,000 | 0 | Replace the amount and retain the count. |
| E | 0 | 1,500 | A late first receipt adds one conversion. |
| F | — | — | No eligible campaign credit. |

Amounts are USD cents. Four proposed corrections total −11,000. All five attributed differences total −10,800. The count moves by zero, with two count corrections. Try a lookback of 119 instead of 120 minutes. B loses eligibility even though the cancellation still exists in the source. A short review window escalates old corrections rather than erasing them.

```sh
python -I -B -S workflows/changes.py adjustments --demo --record A --memo
python -I -B -S workflows/desk.py adjustments --demo --corrected --compare
python -I -B -S workflows/tradeoffs.py adjustments --demo --memo
```

## 3. Forecast reconstruction

[Try the meeting](../docs/workbench.html#review-vintages) · [CRM versions](../skills/gtm-crm-vintage/references/input.md) · [Rates](../skills/gtm-rate-vintage/references/input.md) · [Period](../skills/gtm-forecast-inclusion/references/input.md) · [Citations](../skills/gtm-hindsight-check/references/input.md)

Hold the meeting at 600 and inspect receipts through 900. Apply the business time first and the warehouse receipt cutoff independently. A’s revision effective at 590 was first known at 640. Keep the frozen version, the corrected historical version and the present version distinct. The published line cites the later version. Even a generous amount tolerance cannot make that source timely.

Apply an archived conversion ratio in reporting minor units per local minor unit. A rate exactly as old as its lifetime has expired. Round once to the reporting unit at translation and again at weighting. Compare the gross line before deciding whether to include it. C and D differ by +20 and −20 cents. The net gap cancels, the gross discrepancy remains 40. At 20 cents tolerance C can return to open pipeline. D stays below the confidence floor.

B and F contribute 6,125 and 5,063 USD cents of reproducible weighted open pipeline. Keep E’s 1,650 cents of wins separate. The linked amounts describe the supported subset only. Recheck citations, absent rates and excluded lines before using a total.

```sh
python -I -B -S workflows/desk.py vintages --demo --corrected --trace A
python -I -B -S workflows/tradeoffs.py vintages --demo --memo
```

## 4. Fulfillment and weekly metrics

[Try the close](../docs/workbench.html#review-dispatches) · [Shipments](../skills/gtm-shipment-grain/references/input.md) · [Reversals](../skills/gtm-settlement-links/references/input.md) · [Bridge](../skills/gtm-queue-bridge/references/input.md) · [Watermarks](../skills/gtm-feed-closure/references/input.md)

Count physical dispatches and completed obligations independently. Hub A uses two shipments for one job. B completes two jobs with a single shipment. Across supported lanes six dispatches complete five jobs. A’s net receipt is USD 1,100.00. B’s is EUR 400.00. Keep each currency on its own line.

For A the displayed queue reads one then one. Counting every obligation at both dates gives two then one. The change in definition adds one to the display. Report both effects and withhold a rate. E has a zero denominator. F's most recent inspection was at 958 but its order feed covers only through 899. It cannot support the 900 close. A recent poll alone proves nothing about event coverage.

```sh
python -I -B -S workflows/desk.py dispatches --demo --corrected --trace A
python -I -B -S workflows/tradeoffs.py dispatches --demo --memo
```

## Run a local handoff

Use Python 3.11 or later from the repository root. Replace `intake` with `adjustments`, `vintages` or `dispatches`. Every output destination must be new. Try the corrected example before mapping your own approved extract.

```sh
python -I -B -S workflows/desk.py intake --templates review-input --corrected
python -I -B -S workflows/desk.py intake --read review-input/tables --registers review-input/registers --memo
python -I -B -S workflows/desk.py intake --read review-input/tables --registers review-input/registers --warehouse review.sqlite
python -I -B -S workflows/tradeoffs.py intake --read review-input/tables --registers review-input/registers --warehouse planning.sqlite
```

- The registers shipped with demo templates exist for those fictional tables alone. Obtain an independent roster for each real export. Preserve scope, source, currency, validity, dates, control totals and stable identifiers. A private export never belongs in version control.
- Minute offsets start at 00:00 UTC six dates before `as_of`. All four packets must use the same review cutoff and, when present, the same freeze or close. A common calendar date alone cannot establish this. An event exactly on an exclusive close belongs in the next period.
- `HOLD` with unverified population suppresses the decision. A checked hold can show a diagnostic subset. A planning comparison requires a reconciled baseline. `REVIEW` always means a human still decides.
- Use the [review queries](../warehouse/timing-review.sql) and [planning queries](../warehouse/timing-planning.sql) against their respective SQLite files. Native settlement balances include their own currency. An incomplete lane leaves the complete currency total unavailable. Keep output files private.

The [integration patterns](patterns.md) explain how to preserve the first receipt, decide which revisions belong to a close and separate evidence changes from policy simulations.
