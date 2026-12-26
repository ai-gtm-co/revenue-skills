# Choose your team

[All 121 skills](CATALOG.md) · [Folder review](docs/bring-your-data.md) · [Meeting agenda](docs/agenda.md)

Pick one business question. Preview a pack, then copy it into a new private folder. Each pack has complete skill folders, the example commands, expected results for runnable checks, terms and a file inventory. The pack command creates a standalone copy. For an agent’s skills directory, use [the installer](docs/agents.md#install-a-folder) and choose a team such as `python -I -B -S gtm.py install --team migration --to ../skills --dry-run`. Omit `--dry-run` to install after previewing the selection.

~~~sh
python -I -B -S gtm.py pack
python -I -B -S gtm.py pack migration
python -I -B -S gtm.py pack migration --to ../crm-review
~~~

Open README.md in the new folder. A complete pack includes pack.json. Use a new destination if a copy was interrupted. The original library keeps the shared playbook runner, the warehouse and the export tools. Each skill has its own guide.

| Team | Skills | Preview |
| --- | --- |
| [CRM migration and data quality](#crm-migration-and-data-quality) | 11 | `gtm.py pack migration` |
| [Inbound and territory operations](#inbound-and-territory-operations) | 14 | `gtm.py pack inbound` |
| [Demand generation and lifecycle](#demand-generation-and-lifecycle) | 17 | `gtm.py pack growth` |
| [Sales engineering and enablement](#sales-engineering-and-enablement) | 21 | `gtm.py pack sales` |
| [Pipeline and forecast management](#pipeline-and-forecast-management) | 13 | `gtm.py pack forecast` |
| [Deal desk and revenue accounting](#deal-desk-and-revenue-accounting) | 16 | `gtm.py pack commercial` |
| [Renewal and expansion](#renewal-and-expansion) | 13 | `gtm.py pack retention` |
| [Revenue data and automation](#revenue-data-and-automation) | 16 | `gtm.py pack data` |

## CRM migration and data quality

**Can the team switch systems without changing account ownership or dropping an event?**

Bring a source export, a staged export, a separately prepared roster and the site crosswalk.

Pause cutover when a population, site or replay cannot be reconciled.

~~~sh
python -I -B -S gtm.py demo data-quality
python -I -B -S gtm.py pack migration --to ../migration-review
~~~

- **CRM cutover** · [data quality](skills/gtm-data-quality/SKILL.md), [crm migration](skills/gtm-crm-migration/SKILL.md), [event delivery](skills/gtm-event-delivery/SKILL.md), [migration parity](skills/gtm-migration-parity/SKILL.md)
- **Revenue data incident** · [identity review](skills/gtm-identity-review/SKILL.md), [sync replay](skills/gtm-sync-replay/SKILL.md), [data freshness](skills/gtm-data-freshness/SKILL.md)
- **Account research triage** · [site resolution](skills/gtm-site-resolution/SKILL.md), [source refresh](skills/gtm-source-refresh/SKILL.md), [signal lineage](skills/gtm-signal-lineage/SKILL.md), [research queue](skills/gtm-research-queue/SKILL.md)

## Inbound and territory operations

**Can the right owner act before the original deadline?**

Bring dated arrivals, available territories, access decisions, delivery records and the original response clock.

Keep the restriction in force if reachability, permission or ownership is unclear.

~~~sh
python -I -B -S gtm.py demo contact-eligibility
python -I -B -S gtm.py pack inbound --to ../inbound-review
~~~

- **Inbound response and routing** · [contact eligibility](skills/gtm-contact-eligibility/SKILL.md), [lead response](skills/gtm-lead-response/SKILL.md), [sequence health](skills/gtm-sequence-health/SKILL.md), [route audit](skills/gtm-route-audit/SKILL.md)
- **From signal to sales owner** · [evidence expiry](skills/gtm-evidence-expiry/SKILL.md), [signal review](skills/gtm-signal-review/SKILL.md), [enrichment plan](skills/gtm-enrichment-plan/SKILL.md), [assignment handoff](skills/gtm-assignment-handoff/SKILL.md)
- **Inbound response coverage** · [receipt lag](skills/gtm-receipt-lag/SKILL.md), [business clock](skills/gtm-business-clock/SKILL.md), [owner acceptance](skills/gtm-owner-acceptance/SKILL.md), [deadline queue](skills/gtm-deadline-queue/SKILL.md)
- **Human procedures** · [reply triage](skills/gtm-reply-triage/SKILL.md), [deal suggestions](skills/gtm-deal-suggestions/SKILL.md)

## Demand generation and lifecycle

**Which campaigns deserve another dollar once the conversion window closes?**

Bring spend, audience membership, exclusions, delivery receipts, conversion history and the attribution window.

Withhold the rate if exposure, eligibility or the observation window is incomplete.

~~~sh
python -I -B -S gtm.py demo segment-fit
python -I -B -S gtm.py pack growth --to ../growth-review
~~~

- **Acquisition quality** · [segment fit](skills/gtm-segment-fit/SKILL.md), [funnel cohorts](skills/gtm-funnel-cohorts/SKILL.md), [campaign attribution](skills/gtm-campaign-attribution/SKILL.md), [spend efficiency](skills/gtm-spend-efficiency/SKILL.md)
- **Campaign decision review** · [audience transition](skills/gtm-audience-transition/SKILL.md), [journey collision](skills/gtm-journey-collision/SKILL.md), [holdout integrity](skills/gtm-holdout-integrity/SKILL.md), [campaign margin](skills/gtm-campaign-margin/SKILL.md)
- **Campaign allocation** · [flight window](skills/gtm-flight-window/SKILL.md), [creative clearance](skills/gtm-creative-clearance/SKILL.md), [audience pressure](skills/gtm-audience-pressure/SKILL.md), [campaign portfolio](skills/gtm-campaign-portfolio/SKILL.md)
- **Conversion correction review** · [conversion receipts](skills/gtm-conversion-receipts/SKILL.md), [touch window](skills/gtm-touch-window/SKILL.md), [conversion revisions](skills/gtm-conversion-revisions/SKILL.md), [report reopening](skills/gtm-report-reopening/SKILL.md)
- **Human procedures** · [campaign diagnosis](skills/gtm-campaign-diagnosis/SKILL.md)

## Sales engineering and enablement

**Can a seller make this claim to this account and still deliver the promised demo?**

Bring the buyer brief, permitted source editions, cited claims and current specialist availability.

Withhold unsupported claims. Recheck permissions and capacity before making a commitment.

~~~sh
python -I -B -S gtm.py demo motive-brief
python -I -B -S gtm.py pack sales --to ../sales-review
~~~

- **Buying committee review** · [motive brief](skills/gtm-motive-brief/SKILL.md), [buying group](skills/gtm-buying-group/SKILL.md), [claim review](skills/gtm-claim-review/SKILL.md), [question plan](skills/gtm-question-plan/SKILL.md)
- **Specialist scheduling** · [demo fit](skills/gtm-demo-fit/SKILL.md), [slot obligations](skills/gtm-slot-obligations/SKILL.md), [demo margin](skills/gtm-demo-margin/SKILL.md), [specialist matching](skills/gtm-specialist-matching/SKILL.md)
- **Product claims and localization** · [feature scope](skills/gtm-feature-scope/SKILL.md), [claim math](skills/gtm-claim-math/SKILL.md), [localization parity](skills/gtm-localization-parity/SKILL.md), [content lineage](skills/gtm-content-lineage/SKILL.md)
- **Sales enablement evidence** · [edition selection](skills/gtm-edition-selection/SKILL.md), [quote anchor](skills/gtm-quote-anchor/SKILL.md), [reader access](skills/gtm-reader-access/SKILL.md), [answer reuse](skills/gtm-answer-reuse/SKILL.md)
- **Customer reference selection** · [reference rights](skills/gtm-reference-rights/SKILL.md), [outcome basis](skills/gtm-outcome-basis/SKILL.md), [reference fit](skills/gtm-reference-fit/SKILL.md), [advocate load](skills/gtm-advocate-load/SKILL.md)
- **Human procedures** · [plan fit](skills/gtm-plan-fit/SKILL.md)

## Pipeline and forecast management

**Would the forecast survive the data cutoff and the same staffing budget?**

Bring dated opportunity snapshots, stage policies, staffing limits and historical rate vintages.

Rebuild the comparison if any information arrived after its stated cutoff.

~~~sh
python -I -B -S gtm.py demo stage-integrity
python -I -B -S gtm.py pack forecast --to ../forecast-review
~~~

- **Pipeline and forecast** · [stage integrity](skills/gtm-stage-integrity/SKILL.md), [pipeline bridge](skills/gtm-pipeline-bridge/SKILL.md), [pipeline coverage](skills/gtm-pipeline-coverage/SKILL.md), [forecast audit](skills/gtm-forecast-audit/SKILL.md)
- **Territory and forecast review** · [routing simulation](skills/gtm-routing-simulation/SKILL.md), [deal momentum](skills/gtm-deal-momentum/SKILL.md), [warehouse grain](skills/gtm-warehouse-grain/SKILL.md), [forecast scenarios](skills/gtm-forecast-scenarios/SKILL.md)
- **Forecast reconstruction** · [crm vintage](skills/gtm-crm-vintage/SKILL.md), [rate vintage](skills/gtm-rate-vintage/SKILL.md), [forecast inclusion](skills/gtm-forecast-inclusion/SKILL.md), [hindsight check](skills/gtm-hindsight-check/SKILL.md)
- **Human procedures** · [review calibration](skills/gtm-review-calibration/SKILL.md)

## Deal desk and revenue accounting

**Which offer fits the constraints, and what should finance reconcile after booking?**

Bring time-limited approvals, contribution, fulfillment capacity, billing schedules, cash receipts and contract changes.

Escalate expired terms and separate booked, billed, collected and recognized amounts.

~~~sh
python -I -B -S gtm.py demo deal-desk
python -I -B -S gtm.py pack commercial --to ../commercial-review
~~~

- **Quote to commission** · [deal desk](skills/gtm-deal-desk/SKILL.md), [booking handoff](skills/gtm-booking-handoff/SKILL.md), [partner credit](skills/gtm-partner-credit/SKILL.md), [compensation check](skills/gtm-compensation-check/SKILL.md)
- **Month-end close** · [invoice reconciliation](skills/gtm-invoice-reconciliation/SKILL.md), [collections aging](skills/gtm-collections-aging/SKILL.md), [metric contract](skills/gtm-metric-contract/SKILL.md), [recurring bridge](skills/gtm-recurring-bridge/SKILL.md)
- **Subscription economics** · [contract ramp](skills/gtm-contract-ramp/SKILL.md), [service credits](skills/gtm-service-credits/SKILL.md), [payment recovery](skills/gtm-payment-recovery/SKILL.md), [cohort payback](skills/gtm-cohort-payback/SKILL.md)
- **Discovery under a deadline** · [response window](skills/gtm-response-window/SKILL.md), [purpose permission](skills/gtm-purpose-permission/SKILL.md), [clarification value](skills/gtm-clarification-value/SKILL.md), [reply evidence](skills/gtm-reply-evidence/SKILL.md)

## Renewal and expansion

**Where does a renewal need intervention before a commercial exception becomes necessary?**

Bring the renewal calendar, usage, onboarding evidence, entitlement history and permitted concessions.

Hold an expansion recommendation if identity, contract scope or the renewal baseline is unresolved.

~~~sh
python -I -B -S gtm.py demo product-activation
python -I -B -S gtm.py pack retention --to ../retention-review
~~~

- **Activation to renewal** · [product activation](skills/gtm-product-activation/SKILL.md), [onboarding risk](skills/gtm-onboarding-risk/SKILL.md), [renewal calendar](skills/gtm-renewal-calendar/SKILL.md), [renewal triage](skills/gtm-renewal-triage/SKILL.md), [expansion signals](skills/gtm-expansion-signals/SKILL.md)
- **Renewal concessions** · [concession policy](skills/gtm-concession-policy/SKILL.md), [renewal uplift](skills/gtm-renewal-uplift/SKILL.md), [renewal exposure](skills/gtm-renewal-exposure/SKILL.md), [retention portfolio](skills/gtm-retention-portfolio/SKILL.md)
- **Lifecycle and revenue measurement** · [lifecycle journey](skills/gtm-lifecycle-journey/SKILL.md), [incrementality](skills/gtm-incrementality/SKILL.md), [usage metering](skills/gtm-usage-metering/SKILL.md), [forecast backtest](skills/gtm-forecast-backtest/SKILL.md)

## Revenue data and automation

**Can a workflow absorb late data, retries and manual review within its capacity?**

Bring partition inventories, event and shipment keys, delivery evidence, staffing rates and workload estimates.

Stop the backfill when coverage or idempotency is unproven. Budget for human rework separately.

~~~sh
python -I -B -S gtm.py demo schema-impact
python -I -B -S gtm.py pack data --to ../data-review
~~~

- **Warehouse repair** · [schema impact](skills/gtm-schema-impact/SKILL.md), [partition health](skills/gtm-partition-health/SKILL.md), [late arrivals](skills/gtm-late-arrivals/SKILL.md), [backfill budget](skills/gtm-backfill-budget/SKILL.md)
- **Fulfillment and weekly reporting** · [shipment grain](skills/gtm-shipment-grain/SKILL.md), [settlement links](skills/gtm-settlement-links/SKILL.md), [queue bridge](skills/gtm-queue-bridge/SKILL.md), [feed closure](skills/gtm-feed-closure/SKILL.md)
- **Workflow economics** · [effort budget](skills/gtm-effort-budget/SKILL.md), [staffing queue](skills/gtm-staffing-queue/SKILL.md), [rework drivers](skills/gtm-rework-drivers/SKILL.md), [automation payback](skills/gtm-automation-payback/SKILL.md)
- **Capacity and experiment design** · [territory capacity](skills/gtm-territory-capacity/SKILL.md), [reopen review](skills/gtm-reopen-review/SKILL.md), [pilot pairs](skills/gtm-pilot-pairs/SKILL.md), [policy review](skills/gtm-policy-review/SKILL.md)

## Start small with a role

For a Monday pipeline review, install just the four skills below. Inspect the first command, then use a private destination where your agent discovers skill folders.

```sh
python -I -B -S gtm.py pack pipeline
python -I -B -S gtm.py install --role pipeline --to ../skills --dry-run
python -I -B -S gtm.py install --role pipeline --to ../skills
python -I -B -S gtm.py suggest "What caused our pipeline movement since Friday?" --role pipeline
```

| Role | Team | Included decisions |
| --- | --- | --- |
| `pipeline` | forecast | Stage evidence, movement bridge, coverage, forecast accuracy |
| `lead-desk` | inbound | Contact eligibility, routing, staffed response |
| `campaigns` | growth | Attribution, holdout integrity, acquisition cost |
| `cutover` | migration | Data quality, migration planning, readback |
| `renewals` | retention | Notice deadlines, renewal triage, expansion signals |
| `seller` | sales | Account brief, buying group, claim review |
| `billing` | commercial | Billing schedule, receivables, payment recovery |
| `data-ops` | data | Schema impact, partition health, late arrivals |

Each role selects three or four complete Python skills from the corresponding team. For a portable copy use `gtm.py pack pipeline --to ../pipeline-pack`. The folder includes an inventory. Run its example from the pack root. A pack is independent of the managed installation.

From a new release, add `--update --dry-run` to the install command to preview an upgrade. Use `--remove --dry-run` to preview removal. Omit `--dry-run` only for the intended operation. An unchanged install is a no-op. A managed role records its version and exact file hashes in `.revenue-ROLE.json`. Keep that receipt. Local modifications, unmanaged folders, changed membership, extra files or links stop the operation before replacement. Preserve local edits and use a fresh destination in those cases. Avoid concurrent editing. An interrupted folder swap can leave a lock or private staging directory. Preserve both until you have reconciled the installed files and receipt.

The [selection rules](workflows/roles.json) match literal English phrases. `suggest` can return SUGGEST, CLARIFY, NO_MATCH or DECLINE. It never runs a skill. Use `find` for the entire catalog. The [58 routing examples](checks/selection.json) cover the 25 role skills, ambiguity, requests for external actions and unrelated questions. Run `python -I -B -S checks/check_roles.py` to see mismatches and unsafe suggestions. This is a deterministic regression set. It provides no estimate of a model's accuracy.
