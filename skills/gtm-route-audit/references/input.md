# Territory routing audit input

One record per canonical account. Resolve duplicates first. `permission` is `allow`, `hold` or `deny` for the declared motion. `owner` is a required owner lock when present. A candidate is eligible only when explicitly listed in the account’s `fit` object and the representative covers its region. The fit points are integer, supplied by the owner, nonnegative and capped at 10,000. No ranking is inferred from message text.

Capacity includes committed work. The optimizer routes the most eligible accounts, then maximizes total supplied fit. A reference first-fit walk uses input order and the best available fit with alphabetical tie breaks. Free capacity is measured in equivalent account slots. The reference and optimization never modify a source. Bound one case to 250 accounts and 32 representatives.

## Example files

- [routing.json](../examples/routing.json)
