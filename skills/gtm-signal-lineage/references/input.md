# Independent signal corroboration inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Reports are keyed by report ID and grouped by investigation. All reports in a group must have one account, event and primary source. The primary source names the page being refreshed. Origin identifies the upstream reporter, so multiple copies can share it. A report must be observed by the cut and not yet withdrawn. An unverified attribution blocks the group. A lone denial and a mixed group are both disputed. Set the minimum number of distinct positive origins in parameters. The source identifies the collected file, which can contain multiple reports. All reports for one case must describe the same site, body, extraction rule and event. Document the original publisher for each report separately.

## Worked example

C has two copied reports from one origin. They count once. F has a contradictory report. Resolving the undocumented origin for A supplies its second contribution.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
