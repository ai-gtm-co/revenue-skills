# Account and site resolution inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Each targets row identifies an investigation, a domain, a region, an optional branch and a proposed CRM account. Each directory row represents one registered branch, with a separate active flag. Domains are plain ASCII hostnames. Comparison ignores case and a single final dot. Do not strip subdomains or infer aliases.

A missing site is usable only when exactly one active branch matches the domain and region. The proposed account must then match the roster. A duplicated branch key invalidates the source.

## Worked example

A has two active sites on atlas.example. Adding East resolves the site. Selecting the first matching row would create a plausible but unsupported assignment.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
