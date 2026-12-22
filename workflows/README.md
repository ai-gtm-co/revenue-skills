# Revenue workflows

**Choose the first artifact you want someone to review.** Start with a narrow reporting period and an independent source for the records you expect to see.

| You already have | You need to produce | Open |
| --- | --- | --- |
| A wide CRM export | A field map with units, unused columns and a roster check | [CSV mapping](../docs/projection.md) · [Local operation](operate.md) |
| Campaign, opportunity and payment records | A credit comparison that reconciles to applied cash | [Campaigns to cash](campaigns.md) |
| A stack of results from different owners | A meeting agenda that catches duplicates and missing checks | [Review queue](../docs/agenda.md) |
| A connector or scheduled export | A repeatable handoff with a named owner and a stop condition | [Integration patterns](patterns.md) |

For a new process, record the owner, decision time, reporting scope and evidence required to release a hold. When a source changes, rerun against the original population before merging the result into the next report.

[Time and reporting workflows](timing.md) · [Evidence workflows](evidence.md) · [Portfolio decisions](allocation.md) · [Review desk](reviews.md) · [CRM to forecast](operations.md) · [Integration patterns and editable team agendas](patterns.md) · [Warehouse models and queries](../warehouse/README.md)

Use the [offline workbench](../docs/workbench.html) to choose a question, try a correction and inspect the inputs. Open the file locally from this checkout so the source links work. It contains only fictional examples, reads no local exports and makes no network requests. The commands below run from the repository root.

Python 3.11+ and its standard library cover the linked book, tabular adapter and most plays. Use SQLite 3.37+ through Python for the book. Discovery and capacity also need Node.js 22.13+ for the two decision engines. No service setup is required.

## Review a reply before changing the deal

Use the [five reply procedures](../docs/reply-guides.md) to distinguish a price request, an internal handoff and an opt-out. Each is a human review with a worked decision.

## Follow campaign evidence to a payment

[Compare first-touch, equal and last-touch credit](campaigns.md) on the same customer book. Two tours through the evidence answer different questions. What was recorded by the end of opening day? What has arrived by the report date? A $500 win changes classification while the payments remain fixed. Use one command to inspect the $10 of unapplied cash and the invoice that received the remainder.

```sh
python -I -B -S workflows/campaign_cash.py --demo --basis restated --deal O2
```

## Follow a won deal to cash

```sh
python -I -B -S workflows/book.py --demo
python -I -B -S workflows/book.py --demo --view orders
python -I -B -S workflows/book.py --demo --simulate order billing
python -I -B -S workflows/book.py --demo --compare workflows/examples/repaired.json
```

The [sample book](examples/book.json) has four wins across three customers. It passes a separate [source control](examples/control.json). Won and billed totals both equal $1,400. The totals conceal eight exceptions.

| Account | What to trace | What can proceed |
|---|---|---|
| A1 | One order is $5 short, the corresponding invoice is $5 short, and a late setup blocks training and launch. | Review the signed lines first. High usage alone cannot establish expansion readiness. |
| A2 | A $520 invoice less a $15 credit exceeds the $500 schedule by $5. A $15 balance is disputed and $10 remains unapplied. | Reconcile the credit, payment and dispute separately. |
| A3 | Two orders, one with two installments, settle through two receipts and four applications. | The account can proceed to an internal expansion review. |

Each `--simulate` option replaces a known set of rows in the bundled exercise only. Combine `order`, `billing`, `cash` and `launch` in any order. The 16 combinations in the guide use the same calculation as the CLI. The [corrected book](examples/repaired.json) clears all eight findings, leaves a $5 balance within terms and makes two accounts ready for expansion review. Corrected values must come from the relevant source in a real comparison.

For your own approved, pseudonymous exports, follow [the two contracts and table map](../schemas/README.md). The independent control belongs to the source steward. Never infer missing approvals, recreate the expected population from the export under review or fill unknown amounts with zero.

```sh
python -I -B -S workflows/book.py --book /private/book.json --control /private/control.json --aggregate
python -I -B -S workflows/book.py --book /private/book.json --control /private/control.json --compare /private/corrected.json
```

Use `--view orders`, `--view invoices`, `--view deals` or `--view accounts` to inspect one detailed SQL projection. The [warehouse](../warehouse/revenue.sql) is built in memory. All joins and sums use integer minor units. Each child is grouped before it is joined. Inspect `P3` in the order view. Joining lines directly to installments would double $200 to $400.

### Start with CSV exports

```sh
python -I -B -S workflows/tabular.py --templates fictional-export
python -I -B -S workflows/tabular.py --read fictional-export --control workflows/examples/control.json
```

The first command needs a new directory name and writes only fictional rows plus a `columns.json` map. It refuses an existing path. Use those headers as templates in a separate private location. Preserve stable IDs as text and money as integer minor units. Set a different source header by changing only the **value** in the corresponding table map. For example, map `"amount"` to `"Contract value (cents)"` when those units match. Each field needs exactly one source column. Omit extra columns upstream. Use comma-separated UTF-8, an optional byte order mark, ISO dates, lowercase `true` or `false`, and an empty field only for a nullable value. Avoid spreadsheet conversions that strip leading zeros.

The read command returns aggregates by default. Add `--emit-book` only in a private environment when you need the full controlled input on standard output. A checked book can still have held records. An unverified population cannot be emitted. The adapter never creates the independent control.

## Run a team review

```sh
python -I -B -S workflows/play.py
python -I -B -S workflows/play.py commercial --demo
python -I -B -S workflows/play.py commercial --practice
python -I -B -S workflows/play.py commercial --plan
python -I -B -S workflows/play.py commercial --agenda /private/agenda.json
```

Choose a play by the question. The [play definitions](plays.json) list each owner question and the checks that must finish first.

| Play | Decision | Important dependency |
|---|---|---|
| `acquisition` | Which audience and campaign findings survive the same observation window? | Retain a separate denominator for fit, conversion, attributed value and cost. Recheck immature spend at the next complete cut. |
| `inbound` | Is the problem service coverage, permission, or lack of an eligible owner? | Check missing shift coverage separately from owner capacity. A route review cannot permit outreach. |
| `discovery` | What can the team substantiate, and is another question worth the delay? | Record only supported facts. Preserve the fallback and keep any question internal until separately approved. |
| `pipeline` | How much coverage is reliable when close dates or labels change? | Separate evidence gaps from genuine movement. Preserve frozen forecasts when labels arrive late. |
| `capacity` | Is there a feasible pilot, and what would justify a wider change? | Price displaced work first. Freeze the assignment unit and retain the possibility of harm in the decision record. |
| `commercial` | Does the proposed credit trace to the signed revision? | Keep partner allocation and modeled compensation distinct. Hold changes to payroll until the statement owner reconciles the dispute. |
| `close` | Which balances and movements can be explained without netting away individual errors? | Reconcile invoices and cash separately from recurring revenue. Distinguish a changed metric rule from underlying business movement. |
| `retention` | What needs service, measurement or contract review before an expansion conversation? | Preserve the notice calendar even while a commercial recommendation is on hold. Review service problems before expansion. |
| `reliability` | Where is the earliest trustworthy point in the data flow? | Preserve the checkpoint. Verify source mappings before considering replay and recheck dependent outputs after any repair. |
| `migration` | Can the destination be reconciled without replaying an uncertain change? | Keep the old source available. Resolve the earliest hold, collect a fresh readback and verify protected preferences before considering a switch. |
| `planning` | Which leads lose service and what evidence supports the period forecast? | Protect the uncovered territory and show the forecast range after reconciling the booking grain and checking buyer evidence. |
| `signals` | Do the original sources justify research, and who would own the next task? | Resolve disputed proof and compare incremental coverage before reviewing temporary assignments. Keep quota credit separate. |
| `lifecycle` | Which follow-ups remain appropriate and what can the results support? | Separate optional contact decisions, randomized comparisons, model accuracy and realized charges. A conversion cannot settle a billing exception. |
| `economics` | How much of the old workload, queue and operating cost remains? | Count every arrival. Audit repairs and staff coverage before comparing the realized capacity value with the cost of a build. |
| `journeys` | What should stay out of the next wave and how much confidence does the prior holdout deserve? | Keep today's exclusions separate from earlier treatment assignment. Reconcile the groups before comparing margin. |
| `subscriptions` | Which subscription amounts are defensible and which balances still need evidence? | Rebuild the base charge before applying credits. Distinguish pending payment evidence from a confirmed failure. Reconcile acquisition separately. |
| `backfills` | Which data can be trusted and which partition requires a controlled rebuild? | Locate affected consumers, recover the business-day differences, then plan the replay from confirmed revisions and a bounded window. |

`--demo` exercises exceptions. A held review blocks dependent decisions, while independent checks can still run. In the commercial play, an unresolved margin approval blocks the booking review and the commission comparison. Partner checks remain independent. `--practice` exercises the other branch with a separate fictional set. Its earlier evidence cut, additional approvers, later outcomes and different test populations are rehearsal conditions. Never remove a suppression, move a cutoff or select a favorable population to clear an actual hold.

`--plan` prints a JSON template. Save it in a new private folder, put the files under that folder and keep the job order intact. Paths must be relative, regular and local. The runner checks that the inputs exist. It skips parsing a waiting job. Inputs using the common contracts must agree on scope, cutoff and currency for the steps that run. Other tools have their own clocks and cohorts. Check those explicitly. These plays sequence independent questions and never join their subject lists or pass a result to the next tool. Use the linked book when you need a verified cross-system join.

## Read the result

- A malformed file or invalid command exits with code 2 and yields no usable report. A completed computation returns code 0, including when the data requires a hold.
- `HOLD` with `UNVERIFIED` withholds the full population. Check the independent roster, dates, join keys and source completeness. A comparison with an unverified side withholds both sides.
- `HOLD` with `CHECKED` isolates exceptions. Counts of findings can overlap. Held value in the linked book counts the affected customer's won value once. It is exposure for review, never an estimate of loss.
- `WAIT` identifies the first blocked prerequisites. No result is computed for that step.
- `REVIEW` permits an internal human review only. No command sends messages, posts entries, assigns owners, changes a CRM, enrolls a contact, releases compensation or approves a purchase. A pending launch can still prevent expansion even when it is on schedule.
- Keep details, aggregate amounts and small counts private. These examples are for operating review. Confirm dates, policy, rights and approvals at the source before acting.
