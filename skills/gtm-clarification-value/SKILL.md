---
name: gtm-clarification-value
description: "Compare an immediate fallback against a paid clarification with yes, no and silence scenarios. Use for a break-even threshold, a protected minimum or an unweighted decision when waiting can destroy value."
---

# Clarification value under silence

Write down the immediate value and both route expiries first. Charge the fee in every branch. A reviewed yes can take the better surviving route. A no or silence can only use the remaining standard option.

Show the worst branch beside the mean and threshold. An unweighted comparison should provide bounds without selecting a paid question. Keep the next permission decision separate.

## Is the improvement worth losing the fallback?

Check all three scenario weights or leave the complete distribution unspecified. A modeled draft is an internal comparison only. It cannot authorize a question, disclosure or proposal.

## Try the decision

Read the [contract and worked example](references/input.md). From this folder with Python 3.11 or later, run the original case and compare it with a changed edition.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

For an approved local export, pass the JSON path in place of `--demo`. To compare two files use `scripts/compare.py --before first.json --after second.json`. Match the same population and review any change of cutoff or parameters. The [decision card](references/decision.json) lists the measures. Use `--aggregate` to omit individual rows.

Report the decision to sales strategy with the supporting IDs, the reason for each exception and the next evidence to obtain. Withhold conclusions on an unverified population. REVIEW still requires human judgment. For the adjacent decision see `gtm-purpose-permission`.
