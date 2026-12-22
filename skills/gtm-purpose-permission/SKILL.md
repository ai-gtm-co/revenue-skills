---
name: gtm-purpose-permission
description: "Rehearse whether a scoped clarification and its hypothetical reply can be considered under supplied evidence. Use when a permission may expire or be withdrawn after the initial eligibility check."
---

# Clarification permission at use and reply

Use an opaque subject ID and one exact purpose and channel. Supply the relevant grant as of the simulated decision, retaining known revocations. Check both the start and the arrival. Keep denied scope, missing evidence and an expired right distinct.

Report only the disposition and the evidence the steward must verify. An explicit denial can be a fully resolved outcome. A future grant cannot revive an earlier blocked question.

## Does the permission still cover this purpose when the answer arrives?

Confirm the exact subject, purpose, channel and grant evidence for both moments. A local permission model never grants actual access, legal clearance or contact authority.

## Try the decision

Read the [contract and worked example](references/input.md). From this folder with Python 3.11 or later, run the original case and compare it with a changed edition.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/compare.py --demo
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

For an approved local export, pass the JSON path in place of `--demo`. To compare two files use `scripts/compare.py --before first.json --after second.json`. Match the same population and review any change of cutoff or parameters. The [decision card](references/decision.json) lists the measures. Use `--aggregate` to omit individual rows.

Report the decision to data stewardship with the supporting IDs, the reason for each exception and the next evidence to obtain. Withhold conclusions on an unverified population. REVIEW still requires human judgment. For the adjacent decision see `gtm-reply-evidence`.
