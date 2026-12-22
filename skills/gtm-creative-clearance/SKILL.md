---
name: gtm-creative-clearance
description: "Check campaign creative, landing-page revision, channel and market against a dated approval covering the full flight. Use after a copy edit, link change, market expansion or campaign extension."
---

# Creative and destination clearance

Keep the approval register separate from the publishing export. Match the exact asset, version, page, page revision, channel and market. A reused campaign name cannot establish coverage.

Check the unresolved differences and the first uncovered day. Request a fresh review if a link changed or the proposed schedule outlasts the grant.

## Was the current destination reviewed with this version of the creative?

Retrieve the approval for this exact asset, landing revision, market and flight interval. Clearance is evidence for a reviewer and never starts a campaign.

## Try the decision

Read the [contract and worked example](references/input.md). From this folder with Python 3.11 or later, run the original case and compare it with a changed edition.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

For an approved local export, pass the JSON path in place of `--demo`. To compare two files use `scripts/compare.py --before first.json --after second.json`. Match the same population and review any change of cutoff or parameters. The [decision card](references/decision.json) lists the measures. Use `--aggregate` to omit individual rows.

Report the decision to brand operations with the supporting IDs, the reason for each exception and the next evidence to obtain. Withhold conclusions on an unverified population. REVIEW still requires human judgment. For the adjacent decision see `gtm-flight-window`.
