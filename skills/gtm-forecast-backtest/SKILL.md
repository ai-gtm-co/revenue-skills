---
name: gtm-forecast-backtest
description: "Compare dated revenue forecasts with a benchmark over multiple historical origins. Detect lookahead, immature windows and missing actuals. Report paired absolute error, bias and interval coverage."
---

# Rolling forecast backtest

Break out paired errors by series. Distinguish immature outcomes, missing actuals and features recorded after forecast time. Suppress any ranking change on an undersized series.

With the full repository, run `python -I -B -S workflows/operate.py forecast-backtest --demo --memo` at its root. Keep the complete local JSON with `--out` at a fresh private path. The standalone workflow below uses just this unit.

Obtain forecasts as they were issued and a preselected baseline produced at each origin. Confirm the greatest input availability date across both methods. Pair at one horizon and preserve excluded windows in the result.

Report signed bias, mean absolute error, weighted absolute percentage error, accuracy relative to the baseline and interval coverage. Bring the largest adverse error and any missing outcome to the forecast owner. An undefined ratio stays unavailable.

A positive average can conceal a weak period. Do not select a method solely from overlapping horizons or treat interval coverage as independent observations. Keep replacement evidence and its original snapshot separate.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Which window depends on information first recorded after the forecast was issued?

Recover the frozen feature cut and pair both methods on exactly the same eligible windows. Preserve excluded periods in the comparison. Never fill a missing actual with zero.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-forecast-audit`.
