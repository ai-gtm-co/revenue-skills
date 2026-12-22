# Recurring revenue waterfall input

Start from [the fictional example](../examples/input.json). The result covers one scope, one reporting date and one currency. Use source-system minor units for amounts. Enter integer basis points for rates, where 100 basis points equals one percentage point. Dates are inclusive UTC calendar dates unless the field rule below says otherwise.

## Export fields

Parameters include `opening_date` (ISO date).

- **customers** uses `id` (stable ID), `opening` (minor units or null), `closing` (minor units or null), `prior_customer` (boolean or null).

Opening and closing fields are contracted monthly amounts. Set prior_customer only when pre-opening history is known. Net retention uses closing recurring value for customers positive at opening. Gross retention caps each of those customers at its own opening value. Opening zero leaves both rates undefined.

## Challenge the result

A1 expands, A2 has an unobserved closing value and A3 reactivates. The run withholds portfolio metrics. Restoring the verified zero for A2 records churn, yielding a 12,000 retained balance against a 15,000 opening and 80% net retention.

Run [the repaired export](../examples/repaired.json) through the same script. Then try [a row omitted from the export](../examples/hold.json). The last run must withhold every record and all metrics. Use a steward-supplied ID list for each table. A list copied from the questioned export can miss the same omission. Distinct source labels and counts cannot prove independence.

## Reading the receipt

The complete packet must match `gtm-recurring-bridge/1`. Use stable pseudonymous IDs. A structural error exits with code 2. A valid review returns JSON on standard output. Inspect `result.state` even on exit 0. `UNVERIFIED` blocks the entire population. With `CHECKED`, the `issues` counts can overlap and `held` counts each affected record once. `REVIEW` leaves the decision with the owner. The aggregate option omits the scope identifier and individual records. Small groups and monetary totals can still be sensitive.
