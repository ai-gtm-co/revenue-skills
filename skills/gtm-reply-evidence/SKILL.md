---
name: gtm-reply-evidence
description: "Check a hypothetical clarification outcome against the case, purpose, deadline and terms revision. Use to separate late, silent, stale or unmatched replies from a fresh answer eligible for internal terms review."
---

# Response evidence review

Use a local hypothetical outcome for each question. Keep the correlation token unique and avoid message text. Separate no recorded response from a verified observation of silence at the deadline.

Route a matched yes only to a fresh terms review. Keep a late answer for a new decision. Never carry an earlier right forward from a plausible answer.

## Which answer can a reviewer rely on at this cut?

Reconcile the correlation key, observation time and current terms revision. A verified outcome supplies no permission. Require a separate live review before relying on it.

## Try the decision

Read the [contract and worked example](references/input.md). From this folder with Python 3.11 or later, run the original case and compare it with a changed edition.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

For an approved local export, pass the JSON path in place of `--demo`. To compare two files use `scripts/compare.py --before first.json --after second.json`. Match the same population and review any change of cutoff or parameters. The [decision card](references/decision.json) lists the measures. Use `--aggregate` to omit individual rows.

Report the decision to proposal review with the supporting IDs, the reason for each exception and the next evidence to obtain. Withhold conclusions on an unverified population. REVIEW still requires human judgment. For the adjacent decision see `gtm-response-window`.
