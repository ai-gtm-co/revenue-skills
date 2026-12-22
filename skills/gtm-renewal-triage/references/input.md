# Renewal triage input

Use one row per account per complete week with an ISO Monday start date. `active` counts distinct active units in that week, `eligible` counts units exposed to use and `health` is `ok`, `offline` or `unknown`. Identify the unit before comparing. The default example compares four weeks to the preceding four, using total active unit-weeks divided by total eligible unit-weeks. The current week is excluded even on its final day. Missing, unhealthy or zero-exposure weeks make the comparison unresolved.

One contract per account and one two-decimal currency per review. `value` is an unsigned decimal string. `days` includes the stated last day. `drop_points` is a threshold in percentage points on adoption rates. `incidents` are open critical issues. `contact_allowed` is for routing only and must already have been reviewed at the source.

## Example files

- [renewals.json](../examples/renewals.json)
- [usage.csv](../examples/usage.csv)
