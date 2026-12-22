# From CRM cutover to forecast

[Interactive case](../docs/workbench.html#operations) · [Warehouse dictionary](../warehouse/README.md) · [Integration patterns](patterns.md) · [Other workflows](README.md)

Run these from the repository root with Python 3.11 or later. Everything runs locally on supplied extracts. The example uses fictional USD accounts on November 30, 2026. A report can be reviewed internally. It grants no authority to switch systems, assign work, message a person or post money.

## Start with one decision

```sh
python -I -B -S workflows/operations.py --demo --memo
python -I -B -S workflows/operations.py --demo --account C8
python -I -B -S workflows/operations.py --demo --queue
python -I -B -S workflows/operations.py --demo --compare
```

C8 is the best first trace. The source proposes a more permissive contact preference. The migration keeps the existing denial. An uncertain reply blocks offset 44. The readback shows a permission expansion and routing still excludes the account. The readback's total amount agrees with the proposed book even though C1 and C2 differ by $100 in opposite directions.

| Decision | Original cut | Corrected exercise |
| --- | --- | --- |
| Identity and migration | A4 and A5 share a key. C6 has a stale revision. $1,720 is quarantined. | Four creates, three updates and one unchanged account. |
| Delivery | Offset 43 is the last contiguous receipt. | Eight positions represent seven effects through offset 48. |
| Readback | Net difference $0, gross difference $200 and a broader preference. | All eight expected after-images agree. |
| Assignment | Four eligible leads can be served. L5 loses its territory. | Five eligible leads can be served. Three exclusions remain. |
| Buyer activity | P2 looks active until late and internal events are separated. | A dated meeting and a verified next step resolve the exception. |
| Bookings | O1 matches twice, O2 has no version. $300 of $1,400 matches once. | All four bookings join exactly once. |
| Forecast | $2,850.05 base against $3,000. Two historical outcomes are unresolved. | $2,950 base. The $50 shortfall remains visible. |

The correction is another fictional snapshot. It changes evidence across several systems. Use one overlay at a time for a controlled comparison. The original book of four closed deals stays separate from the five open opportunities. Those opportunities are hypothetical pipeline on the same accounts. Revenue is never attributed to the simulated assignments.

## Try a staffing or pipeline change

```sh
python -I -B -S workflows/operations.py --demo --overlay workflows/scenarios/restore-south.json --compare
python -I -B -S workflows/operations.py --demo --overlay workflows/scenarios/thin-staff.json --detail routing-simulation
python -I -B -S workflows/operations.py --demo --overlay workflows/scenarios/slip-largest.json --memo
python -I -B -S workflows/operations.py --demo --overlay workflows/scenarios/joint-plan.json --account C6
```

The four editable [plans](scenarios) use a closed set of fields. Set `seats` to new total slot budgets, change proposal-only rule IDs in `enable_rules` or `disable_rules`, move listed in-period deals to the day after period end in `slip` and adjust `stress_bps`. Null preserves the rate shock. Restrictions, history, receipt status, booked amounts and ownership stay unchanged. C6 shows why that distinction matters. Its $1,250 deal can slip even when the lead still has a valid assignment.

## Rehearse interruption and recovery

```sh
python -I -B -S workflows/rehearse.py --demo
python -I -B -S workflows/rehearse.py --demo --repaired --interrupt 4
python -I -B -S workflows/rehearse.py --demo --repaired --interrupt 4 --drift C1
```

The original input blocks staging. The corrected simulation saves the rows, receipt map and cursor after four positions, reloads them in memory and replays the full window. Four additional changes are needed. It verifies every after-image and then attempts the inverse. Incrementing C1's version after staging blocks the entire inverse. Neither a real destination nor an operational journal is modified.

## Map your own extract

```sh
python -I -B -S workflows/operations.py --templates exercise
python -I -B -S workflows/operations.py --read exercise --register exercise/register.json --memo
python -I -B -S workflows/operations.py --read exercise --register exercise/register.json --warehouse exercise.sqlite
```

The template action creates a fresh directory of 21 CSVs, `columns.json` and an example `register.json`. Add `--repaired` for a second exercise. For a private export, keep the field names on the left of each mapping. Change the values on the right to match your headers. Use UTF-8, one header row, opaque IDs, lowercase true or false, ISO calendar dates, integer minor units and blank CSV cells only for explicitly nullable fields. Avoid free text. Each file and the assembled packet are limited to 4 MiB. Keep all private exports outside source control.

| Export group | Tables | Required grain |
| --- | --- | --- |
| Account extract | `accounts`, `owners`, `segments` | One row per source account, owner and segment code. |
| Cutover | `targets`, `links`, `planned`, `readback` | Current destination, one crosswalk row per source ID, proposed images and an independently collected destination readback. |
| Integration | `outbox`, `prior`, `evidence`, `bodies` | Stream positions, prior entity revisions, per-key observations and immutable payload references. |
| Assignment | `named`, `leads`, `baseline`, `proposal`, `coverage` | Named owner or null per destination, one request per participating account, two rosters and coverage rules. |
| Pipeline | `deals`, `events`, `history`, `wins`, `versions` | Open opportunities, observations, comparable historical deals, booked transactions and effective account versions. |

Obtain a separate register of expected IDs for every table, including reference data. It must describe the same scope, currency and date as the source. The fictional template is self-contained for practice. An exported register derived from the same rows cannot detect a joint omission. Source labels and digests do not prove independence. Use a trusted steward and never replace an original register to clear a hold.

The joined review evaluates each available independent check and exposes four decisions. A HOLD prevents relying on a downstream preview. A failed population check withholds the whole batch. For strict stop-before-reading dependencies use the migration playbook instead. A malformed input or an unverified integrated batch exits with code 2. A completed diagnostic report can return HOLD with code 0.

Use `--detail` with the short name from the [skill index](../docs/materials.md), without the `gtm-` prefix. Run without a view option for check summaries. `--account` uses the destination ID. The comparison reports changed record IDs and paired metric values. The warehouse action creates one new database after independent SQL checks.
