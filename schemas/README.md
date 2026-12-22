# Revenue book contracts

**Use these contracts when a won opportunity has to reconcile to billing and cash.** Keep the CRM, contract and payment identifiers separate. Two payments can settle one invoice, and one receipt can fund multiple invoices.

1. Freeze the population and reporting date with the [control file](revenue-control.schema.json).
2. Validate the [book](revenue-book.schema.json) and check every foreign key at its stated grain.
3. Compare the [warehouse calculations](../warehouse/README.md) with the control. Trace missing or duplicated relationships back to the owning system before sharing totals.

For a flat account or opportunity export, start with [column mapping](../docs/projection.md) instead. That path has different inputs.

This is a point-in-time operating review of one cohort of won customers. Use one reporting scope, UTC calendar date and currency across every table. Assign stable pseudonymous keys upstream. Amounts use integer minor units for that currency. All tables and fields are required, including explicitly nullable fields. Do not include names, contact details, free text, credentials or extra columns.

| Artifact | Purpose |
|---|---|
| [Book schema](revenue-book.schema.json) · [Example](../workflows/examples/book.json) | Operations export for a single reporting cut |
| [Control schema](revenue-control.schema.json) · [Example](../workflows/examples/control.json) | Independently supplied list of IDs, signed contract keys, billing keys and dates |
| [Relational model](../warehouse/revenue.sql) | SQLite tables, keys and four reconciliation views |
| [CSV adapter](../workflows/tabular.py) | Export header templates and map local columns into the book |
| [Linked workflow](../workflows/README.md) | Run the checks and replay corrected inputs |

Both contracts use JSON Schema Draft 2020-12. The local reader checks the subset used here, requires canonical dates, rejects duplicate keys and accepts integers only. Keep each JSON input within 4 MiB. Each table allows up to 5,000 rows. When splitting a large export, split the control independently by the same complete customer cohorts. Retain all dependent rows. No currency conversion, identity inference or allocation across customers occurs.

## Grain and references

| Table | Each row | Keys and interpretation |
|---|---|---|
| `accounts` | One customer in the reviewed cohort | `id` is the shared account key. `purchased` is the current paid seat count. `incident` marks an open issue. |
| `deals` | One booked win | `account` links to the customer. `amount` is the signed total on the current `revision`. |
| `orders` | One accepted order per win | `deal`, `account` and `revision` must agree with the win. `signed` and implementation `owner` may be null and require review. |
| `lines` | One priced order line | `order` identifies the parent. Sum line amounts before joining to the schedule. |
| `schedule` | One expected billing installment | `order` and `account` must agree. All installments, including future ones, sum to the full contracted value. `due` is the planned invoicing date. |
| `postings` | One posted invoice or credit | `schedule` and `account` identify the billing obligation. `amount` is strictly positive. A credit references the original `invoice` on the same schedule. An invoice has a null reference. |
| `invoices` | One receivable after posted credits, before cash | `id` matches the original invoice posting. `issued` and `account` must agree. `due` is the payment date. `disputed` flags an open dispute. |
| `receipts` | One customer payment | `received` must be on or before the cut. Keep unapplied money visible. |
| `allocations` | One positive application from a receipt to an invoice | A receipt can cover several invoices. An invoice can have multiple applications. Check both ceilings and the customer key. |
| `milestones` | One onboarding task | `done` is the actual completion date or null. `owner` can be null. Review open tasks before considering expansion. |
| `edges` | One prerequisite relationship | `prior` and `later` name milestones on the same account. Cycles and duplicate dependencies invalidate the review. |
| `usage` | One measured period per customer | Provide exactly two contiguous, complete windows through the cut on the same method and seat basis. `active` counts distinct active seats. |

Use `parameters.window_days` for the inclusive length of each usage window and `parameters.min_usage_bps` for the minimum utilization in **both** windows. A rate of 9,000 basis points means 90%. Passing the utilization test is one input to an internal review. An open incident, missing onboarding evidence or unresolved financial exception can change that conclusion.

The cohort must contain at least one won customer. Include at least one milestone per customer, a complete schedule per order, and an invoice or receipt for the receivables review. For an earlier lifecycle stage, use the relevant [individual check](../docs/materials.md) instead. Represent each invoice ID on one schedule. Consolidated invoices spanning several schedules need a reviewed line-level allocation before use here. Keep tax, products, term length and currency basis consistent. Booked value, billed value, receipts and recognized revenue are separate measures. This workflow does not calculate recognized revenue.

## Independent controls

A source steward supplies `scope`, `as_of`, `currency`, `valid_through`, `complete`, and distinct `source` and `reference` labels. The control must cover the same scope, stay valid through the reporting cut, and include the following evidence.

- `expected_ids` contains the exact set of IDs for each table, including credits and dependency edges. A substitute row with the same amount and a different ID fails.
- `contracts` supplies the accepted deal, account, order, revision and amount.
- `billing` maps each schedule to its order. `invoicing` maps each invoice to its schedule. Credits are checked against their original postings separately.

Source labels and equal sets cannot prove provenance or completeness. The control must come from an independently prepared source. Verify custody, cutoff and rights outside the tool. A coordinated error in both sources can pass. Value edits that respect every modeled relationship still need source review. The SQL views complement the contracts and business rules. Running the DDL alone does not perform them.

## Optional campaign evidence

The [campaign workflow](../workflows/campaigns.md) adds two JSON contracts to the book. [Campaign paths](campaign-paths.schema.json) takes opportunities, touches and campaign spend. The [independent register](campaign-register.schema.json) supplies the approved openings, eligibility, dates and budgets. Run `python -I -B -S workflows/tabular.py --campaign-templates example-paths` from the repository root for three fictional CSVs and their header map. Use a new directory. The example files pair with the same four wins as the billing review.

## Reconciliation identities

1. Per order, compare won value with the sum of priced lines and separately with the complete schedule. Use all installments for the latter, including those due in future.
2. Per schedule, due value through the cut less invoices plus credits gives the signed gap. Report the sum of absolute gaps separately from the signed sum.
3. Per invoice, gross posting less its linked credits must equal the receivable before cash. Never deduct credits a second time.
4. Per account, net billed equals applied cash plus the open balance. Cash received equals applied cash plus unapplied cash. A dispute is a subset of the open balance.
5. Per win, follow the linked order to all its schedules, invoices and payment applications. Roll up each invoice once. A receipt can serve several wins. The deal view never attributes unapplied cash.
6. Per customer, count held value once, regardless of the number of issues or orders. A clean aggregate can coexist with record-level discrepancies.

For the 21-table CRM case, follow the [operating workflow](../workflows/operations.md). The [warehouse dictionary](../warehouse/README.md) gives the grain and join rule for each modeled relation. The [CSV adapter](../workflows/patterns.md) can prepare mapped templates for one skill or a full playbook.

For changes in definitions, attribution, territory planning and other review types, the [component index](../docs/materials.md) links 105 standalone input schemas. Those contracts carry their own keyed control, parameters and example exports.

The [four linked reviews](../workflows/reviews.md) keep their original typed input contracts. Verify all four registers and the shared request, person, subscription or partition key before combining results.
