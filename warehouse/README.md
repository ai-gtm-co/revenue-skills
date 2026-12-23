# Revenue snapshot models

**Pick the model that matches the question.** A row in an approval queue, a signed order and an application of cash each have a different key. Preserve those keys through the aggregation.

| Question | Load or inspect | Reconcile against |
| --- | --- | --- |
| Did CRM, orders and delivery agree at the reporting cut? | [Operating model](operations.sql) | [Independent controls](reconcile.sql) · [Operating queries](recipes.sql) |
| What did we bill and how much cash was applied? | [Revenue book](revenue.sql) | [Book contracts and identities](../schemas/README.md) |
| What does an operator need to review? | [Review store](reviews.sql) | [Exception queries](review-recipes.sql) |
| What changes under another policy? | [Scenario store](scenarios.sql) | [Scenario queries](scenario-recipes.sql) |

The reference implementation uses local SQLite. For a warehouse port, freeze one cut first. Compare row counts, distinct keys and amounts by currency at every join before scheduling refreshes.

For [time and reporting workflows](../workflows/timing.md), use [review queries](timing-review.sql) to inspect time left before deadlines, signed corrections, forecast exclusions and balances by currency. Use [planning queries](timing-planning.sql) to compare one changed policy at a time. `native_balance` retains its own currency and can contain an unavailable amount. A missing amount must never be converted to zero.

For the four [evidence workflows](../workflows/evidence.md), run [review queries](evidence-review.sql) against the review database or [planning queries](evidence-planning.sql) against its separate scenario database. Compare restrictions, assignments and policy changes without storing note or quotation text.

For billing, marketing, workload or warehouse repair decisions, start with the [review store](reviews.sql), [six queries](review-recipes.sql) and [export commands](../workflows/reviews.md#query-the-evidence). Its six tables and four views are separate from the cutover warehouse.

[DDL](operations.sql) · [Reconciliation](reconcile.sql) · [Nine operating queries](recipes.sql) · [Build an export](../workflows/operations.md) · [Separate billing book](revenue.sql)

From the project root, use Python 3.11 or later with a SQLite build that supports strict tables and serialization.

```sh
python -I -B -S workflows/operations.py --demo --warehouse original.sqlite
python -I -B -S workflows/operations.py --demo --repaired --warehouse corrected.sqlite
```

Each file holds one cut in one currency. Open it read-only in a local SQLite client. For a shell with the SQLite CLI, run `sqlite3 -readonly original.sqlite ".read warehouse/recipes.sql"`. The Python workflow builds in memory, checks SQL against the independent row calculations and exclusively creates a new destination. A snapshot with open business exceptions remains useful for diagnosis. Check `decision` before using any amount.

## Keys and grain

| Relation | One row per | Join rule |
| --- | --- | --- |
| `run` | Observed cut | Keep its evidence digest with all exports. The digest identifies input content only. |
| `decision` | Operating decision | Any positive blocker count means HOLD. |
| `exception` | Review, record and reason | Count distinct records within a review. Never add exposure across flags. |
| `dim_account` | Planned destination | Current planning attributes and strictest applicable contact restriction. |
| `dim_account_version` | Historical version | Match by natural key and validity at the booking date using only evidence known by the cut. |
| `fact_booking` | Won transaction | Sum visible facts before joining opportunities. |
| `fact_migration` | Source account | Destination is an audit value. A rejected crosswalk can point at a disputed key. |
| `fact_readback` | Union of expected and observed target IDs | Signed delta is observed less expected. Retain both versions. |
| `fact_delivery` | Physical stream position | Repeated offsets of the same logical command share a delivery key. |
| `fact_request` | Qualified inbound request | Requests are unique per account in this planning cut. |
| `fact_route` | Request and plan | Two plans per request. Compare on the request key. |
| `fact_opportunity` | Open deal | Include the observed activity window and the follow-up flag. |
| `fact_estimate` | Open deal | Join one-to-one. A missing rate is distinct from a zero contribution. |

## Views and portability

`v_booking` preserves each visible booking once and counts temporal matches. `v_booking_bridge` explains what a naive join would have added or dropped. `v_route_change` separates newly served, lost, reassigned, retained, excluded and unserved requests. `v_stage` groups open exposure and weighted forecasts by stage. `v_forecast` adds pre-aggregated bookings to the period forecast. `v_account` joins aggregates at the natural account key to avoid a many-to-many product.

The views use ordinary relational SQL. When porting to a warehouse, use fixed-width integers for minor units, native dates, a run ID on every key and a versioned location for late facts. Preserve each source date and knowledge date. Invalidate affected ranges in a new snapshot. Add a unique key and relationship checks for each declared grain. Translate SQLite's `PRAGMA`, `STRICT`, booleans and constraint enforcement for the target engine. The supplied runtime executes SQLite only.

## Expected results

The original booking view has four rows. O1 matches twice, O2 has no eligible version, and O3 and O4 are unique. The booking bridge shows 140,000 visible minor units and 150,000 from a naive join. Resolution brings the unique amount to 140,000. Both snapshots must return zero integrity faults from `reconcile.sql`. The original still carries business exceptions.

Treat these databases as private extracts. Only pseudonymous identifiers are needed. Do not commit locally created snapshots.

## Planning alternatives

Run `python -I -B -S workflows/tradeoffs.py placements --demo --warehouse media.sqlite` from the repository root. Use a fresh file and SQLite 3.37+ with serialization support. Open the [scenario tables](scenarios.sql) and [five queries](scenario-recipes.sql) alongside the [worked decisions](../workflows/allocation.md). This is a separate store per exercise with a single cohort and currency.

| Relation | One row per | Interpretation |
| --- | --- | --- |
| `cut`, `scenario` | Reviewed input cut, then one hypothetical assumption | Scenario 0 is the checked comparison point. Each alternate changes one assumption. |
| `exception` | Scenario and reason | A lower ceiling may make the submitted control infeasible. |
| `measure`, `contrasts` | Scenario and measure | Compare with scenario 0. Null stays null. Monetary amounts use minor units and rates use basis points. |
| `selection`, `choice_changes` | Scenario, policy and choice | Primary records a route, campaign, weighted renewal, internal response, investigation, asset decision, answer treatment or reference assignment. The separate downside policy is for renewals. |
| `movement` | Scenario and affected record | A replacement route can keep the same owner action. A different policy can change an action while retaining the same account. |
| `planning` | Scenario | Pre-aggregate the two detail relations before joining counts. |

The database carries limited identifiers and is unencrypted. Retain it in an approved location. No raw contacts, message bodies or source exports are included. Keep declined, held and unavailable decisions distinct from realized business outcomes.
