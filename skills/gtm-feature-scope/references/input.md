# Feature rollout eligibility inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Put one row per claim in releases. Use the exact claim, revision and scope identifiers shared with the translation register. Compare target plan and market with the release plan and market. Supply a precomputed bucket in 0–9999 from the same cohort key as the release. Never substitute a new random value.

The start day is inclusive. A paused release has no audience. The effective share is the smaller of the approved share and the scenario ceiling. The bucket must be strictly below that share. An unverified release blocks a recommendation.

## Worked example

A belongs to the correct plan and market. Its bucket of 2400 is inside a 25% pilot once the register is verified. At a 20% ceiling it is out. B is generally available to the named audience only. C asks about a different market.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
