# Explain two snapshots

Which movement is visible in the actual rows, and how much did the inclusion rule change? Run from the Revenue Skills source root with Python 3.12. The following example uses fictional exports.

~~~sh
python -I -B -S ops.py week examples/week/before.csv examples/week/after.csv --from-date 2027-01-12 --as-of 2027-01-19 --rules examples/week/stages.json --out ../private-week.json
~~~

**Expected result** — UNVERIFIED (4). Open USD fell from 4,600 to 4,345. One USD 1,400 deal vanished. Check its source before treating that as a loss. Under the opening stage selection the drop would be USD 1,155. Including Discovery at the second cut added USD 900. The EUR 710 exit is a CRM win. Only billing evidence can establish the booked amount.

Supply two full exports with the same scope, exact stable IDs, stage or outcome evidence, owner, amount, currency and close date. Keep the later export second. Use ISO dates. For custom headers and number formats, [review a map](operations.md) with target `pipeline-review` for each file. Supply `--before-plan` and `--plan` respectively. Each map applies only to its own file. Preserve the original exports. A blank or duplicate identity or unresolved stage stops the comparison.

The console shows counts and a native-unit brief. The optional new private JSON file contains changed IDs and source row evidence. Counts overlap when the same deal moves dates and owners. A deal seen for the first time may have entered the reporting scope without being newly created. A later close date is a slip even within a quarter. Reclassifications remove the old face value and add the new currency separately. Missing open prices withhold the financial bridge. Exits use prior open value. Amounts in fields ending in `_minor` use integer minor units.

The optional [stage selection](../examples/week/stages.json) lists exact included open stage labels for each cut. All others are excluded from that selection. The all-open bridge stays independent. The rule effect uses the current rows under both definitions. For source controls, periods, revisions and other policy changes, use [Weekly Close](https://github.com/ai-gtm-co/weekly-close) and [receipt-checked workspaces](intake.md). For cross-system key changes, reconcile the identities with [CRM Diff](https://github.com/samuelgtm/crm-diff) before comparing. User-supplied cut dates alone cannot authenticate source freshness or completeness.
