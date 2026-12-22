# Implementation dependency review input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

- **milestones** uses `id` (stable ID), `account` (stable ID), `owner` (stable ID or null), `due` (ISO date), `done` (ISO date or null).
- **edges** uses `id` (stable ID), `prior` (stable ID), `later` (stable ID).

Each dependency links two milestones for the same account. A milestone is overdue when the due date precedes the cut and completion is missing. Completion evidence must be known by the cut and cannot precede a prerequisite. Missing prerequisites and cycles block the entire graph.

## Challenge the result

Configuration is overdue, so training and launch are blocked. Restoring configuration alone makes training ready for review. Launch remains held until there is separate completion evidence for training. The repair includes both verified dates and leaves launch open.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-onboarding-risk/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
