---
name: gtm-expansion-signals
description: "Review expansion candidates from licensed seat usage over complete consecutive windows. Flag entitlement changes, missing telemetry and unresolved service incidents."
---

# Expansion readiness

Which accounts have sustained utilization pressure on a comparable entitlement?

Check both windows against the same purchased-seat count and collection method. Use distinct active seats. Separate a support incident or adoption decline from capacity pressure. Missing telemetry is never a reason to upsell.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Show sustained high-utilization accounts, remaining seats, incident holds and measurement breaks. A supported signal is a reason for an internal account review only. Never infer buying intent or outreach eligibility.

Verify seat entitlements and resolve open service incidents before an account review. The owner is customer growth operations. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Would usage still indicate expansion after excluding the service disruption?

Compare consecutive complete usage periods and inspect seat limits and active incidents with customer success. Keep recovery from an incident separate from sustained demand.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-usage-metering`.
