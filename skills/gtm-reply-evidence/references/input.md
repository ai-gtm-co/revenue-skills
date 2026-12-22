# Response evidence review inputs

[Original](../examples/input.json) · [Input schema](input.schema.json) · [Revised](../examples/repaired.json)

The question and hypothetical outcome share a case ID and unique token. Use the due minute as the modeled observation cut. Only an affirmative reply observed at that exact cut with matching reviewed revision can support premium review. A negative reply requires a matching token and observation minute. Silence requires an explicitly checked outcome with no receipt time or reviewed terms. Leave the revision null for no and silence.

An early or late observation needs a new cut. Unknown, mismatched or stale evidence is held. Every valid outcome is still conditional on an independent right to consider the question and reply. Use no actual messages or personal data.

## Worked example

Q6 has a positive simulated answer but cites rev1. Correcting the terms evidence to rev2 opens only the internal comparison. QX has a matching yes in both editions but its permission is withdrawn before the due-time check in the linked workflow. QS records a checked silent branch and can only return to the standard option while it remains open.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.
