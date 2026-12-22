---
name: gtm-renewal-uplift
description: "Compare expected renewal contribution with and without a concession under two common demand scenarios. Use to quantify the cost of discounting likely renewals and the renewal probability needed to break even."
---

# Renewal offer economics

Use the same contract period and avoidable service cost for the standard and discounted outcomes. Name two common demand scenarios across the cohort. Record the expected renewal rate without an offer and each conditional rate with an offer.

Separate gains from additional renewals from the concession paid on baseline renewals. Report both scenarios even when one loses money. Treat estimates as assumptions and carry their expiry into the review.

## What renewal rate would cover the concession?

Review the baseline, two contemporaneous scenario rates and age of the evidence. This sensitivity calculation cannot establish a causal effect or predict an individual renewal.

## Try the decision

Read the [contract and worked example](references/input.md). From this folder with Python 3.11 or later, run the original case and compare it with a changed edition.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

For an approved local export, pass the JSON path in place of `--demo`. To compare two files use `scripts/compare.py --before first.json --after second.json`. Match the same population and review any change of cutoff or parameters. The [decision card](references/decision.json) lists the measures. Use `--aggregate` to omit individual rows.

Report the decision to customer success finance with the supporting IDs, the reason for each exception and the next evidence to obtain. Withhold conclusions on an unverified population. REVIEW still requires human judgment. For the adjacent decision see `gtm-retention-portfolio`.
