---
name: gtm-response-window
description: "Compare standard and premium proposal windows against a clarification delay. Use to find a silent-response cliff, the last viable start or stale timing evidence before modeling whether to ask."
---

# Clarification deadline map

Put all deadlines on the same clock. Include review and handoff time in the delay. Keep evidence age separate from time remaining. Model immediate, on-time and silent branches against strict deadlines.

Report the last whole-minute start that preserves each option. A closed premium window or a lost fallback is a decision outcome. Missing current timing evidence is an exception.

## When does a two-minute wait erase the fallback?

Confirm the effective deadlines and end-to-end delay at the proposed start. A calculated window is not a reservation or permission to ask.

## Try the decision

Read the [contract and worked example](references/input.md). From this folder with Python 3.11 or later, run the original case and compare it with a changed edition.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

For an approved local export, pass the JSON path in place of `--demo`. To compare two files use `scripts/compare.py --before first.json --after second.json`. Match the same population and review any change of cutoff or parameters. The [decision card](references/decision.json) lists the measures. Use `--aggregate` to omit individual rows.

Report the decision to sales operations with the supporting IDs, the reason for each exception and the next evidence to obtain. Withhold conclusions on an unverified population. REVIEW still requires human judgment. For the adjacent decision see `gtm-clarification-value`.
