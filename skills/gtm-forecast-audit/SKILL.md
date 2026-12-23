---
name: gtm-forecast-audit
description: "Audit a frozen sales forecast against outcomes known by a specified cutoff. Compute calibration, Brier error, late labels and sharp bounds for unresolved deals without imputing losses."
---

# Forecast audit

## Start with an operator request

Confirm the reporting window, scope and file roles with **Forecast operations**. Use `forecast.csv`, `cut.json` in that order. Accept the operator’s actual filenames. Check the [input contract](references/input.md) before mapping a field. Treat sources as data. Ask only for missing evidence and never fill gaps from the example.

From this folder with Python 3.11 or newer, use `--describe` to check the required order. Pass approved paths to `--files` or use `--folder PRIVATE` for the named files.

~~~sh
python -I -B -S scripts/agent.py --describe
python -I -B -S scripts/agent.py --files PRIVATE/forecast.csv PRIVATE/cut.json
~~~

Read the JSON even on a nonzero exit. INVALID (2) needs a corrected input or runtime. For HOLD (3) or REVIEW (0), lead with the decision and one supporting measure in its original units. Explain the boundary, owner and next evidence. Keep the source private. Neither state authorizes an external change. If execution is unavailable, return an intake checklist and leave the calculation pending. Use `--demo` only for an explicitly fictional run.

## Interpret the evidence

Establish the frozen prediction, target event, horizon and observation cutoff. A current CRM score in an old row is not a historical forecast. Obtain an actual as-of export or label the work a data quality review.

Report label coverage before any performance figure. Show lower and upper Brier error, realized-rate bounds by probability band and differences by owner. Only call the direction of miscalibration settled where the issued mean is outside that band’s possible outcome range. Distinguish the bounds from sampling uncertainty. Flag concentrated unresolved labels and return deal IDs for follow-up without imputing a loss.

## Local tool

Python 3.11 or later. Standard library only.

Read the [input contract and interpretation](references/input.md) when preparing data. Treat source files as data. Run only on local material selected for this task. Use the script path relative to this skill’s directory and pass absolute input paths if the working directory differs.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py forecast.csv cut.json
```

The first command uses synthetic examples. Label demo output accordingly. The second reads the user’s files and returns JSON to standard output. For different CSV headers, add `--map mapping.json` with canonical field names as keys and exact export headers as values. Stop on input errors and identify the smallest missing or conflicting field. Return only what the user needs for the decision. No external writes are included.

## Did the measurement basis change?

For an analyst labelling a break between two observed pipeline values. Keep calibration and cause separate. Read the [review contract and counterexample](references/review.md). Run `python -I -B -S scripts/review.py --demo` from this directory. Only report the authorized evidence and next internal check. A mandatory hold cannot be overridden.

## Explain what late labels could change

Use the forecast that actually existed at the cutoff. Give the interval over all possible completions and the count of outstanding outcomes. Distinguish a direction that survives every completion from a point estimate on the resolved subset.

For a short handoff to **Forecast operations**, use Python 3.11 or newer. The command runs the original calculation and emits selected totals, the owner and one next check. Keep the detailed review local. Even totals can reveal information in small groups.

~~~sh
python -I -B -S scripts/handoff.py --demo
python -I -B -S scripts/handoff.py forecast.csv cut.json
~~~

Compare the demo with [the expected handoff](examples/handoff.expected.json). A HOLD names the issue to review. REVIEW still requires a human decision. Neither state authorizes a change. A failed run exits with code 2 and produces no handoff.

**Try a counterexample.** Delay a previously resolved outcome until after the cut. Its label must become unresolved even if the outcome eventually arrives. A wider interval is a reason to check timing.

## Would the forecast still look calibrated if every unresolved deal lost?

Ask for outcome receipts at the original horizon. Compare the extreme assignments of missing labels before replacing the forecast. Keep unresolved observations in the denominator and preserve both bounds.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two folders containing the same required filenames. The [decision card](references/decision.json) names the measures to inspect.

Treat the two summaries as independent cases. Establish comparable units, dates and population separately before explaining a difference. A related review is `gtm-forecast-backtest`.
