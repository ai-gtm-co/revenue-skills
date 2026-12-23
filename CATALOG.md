# 121 revenue skills

[Use with an agent](docs/agents.md) · [Search offline](Library.html) · [Quickstart](README.md) · [Nine starters](STARTER.md) · [116 input guides](docs/materials.md) · [Five reply procedures](docs/reply-guides.md)

Start with a decision. The first 29 playbooks each combine three to five different executable skills. The five procedures at the end need a human reader.

## Acquisition & lifecycle · 24

### Acquisition quality

Which audience and campaign findings survive the same observation window?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Account fit review](skills/gtm-segment-fit/SKILL.md) | Bound fit scores when account evidence is incomplete | Python |
| [Funnel conversion by entry cohort](skills/gtm-funnel-cohorts/SKILL.md) | Track conversion without double counting recycled leads | Python |
| [Campaign credit reconciliation](skills/gtm-campaign-attribution/SKILL.md) | Split pipeline once across eligible campaigns | Python |
| [Acquisition cost by cohort](skills/gtm-spend-efficiency/SKILL.md) | Compare spend and wins only for mature acquisition cohorts | Python |

`python -I -B -S gtm.py play acquisition`

### From signal to sales owner

Do the original sources justify research, and who would own the next task?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Commercial evidence expiry](skills/gtm-evidence-expiry/SKILL.md) | Identify expired, disputed and superseded proof by claim | Python |
| [Buying signal review](skills/gtm-signal-review/SKILL.md) | Discount stale signals and collapse syndicated evidence | Python |
| [Enrichment budget planner](skills/gtm-enrichment-plan/SKILL.md) | Compare provider order by incremental coverage and credits | Python |
| [Assignment handoff](skills/gtm-assignment-handoff/SKILL.md) | Catch duplicate tasks and quota changes under temporary coverage | Python |

`python -I -B -S gtm.py play signals`

### Lifecycle and revenue measurement

Which follow-ups remain appropriate and what can the results support?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Lifecycle journey simulator](skills/gtm-lifecycle-journey/SKILL.md) | Rehearse exits, consent, waits and cross-campaign contact limits | Python |
| [Campaign holdout analysis](skills/gtm-incrementality/SKILL.md) | Bound conversion lift with missing outcomes and crossover | Python |
| [Usage metering reconciliation](skills/gtm-usage-metering/SKILL.md) | Reprice usage with allowances, marginal rates and replay protection | Python |
| [Rolling forecast backtest](skills/gtm-forecast-backtest/SKILL.md) | Score frozen forecasts and their baseline on identical periods | Python |

`python -I -B -S gtm.py play lifecycle`

### Campaign decision review

What should stay out of the next wave and how much confidence does the prior holdout deserve?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Audience change review](skills/gtm-audience-transition/SKILL.md) | Explain entries, exits and stale memberships at a campaign cutoff | Python |
| [Cross-channel collision review](skills/gtm-journey-collision/SKILL.md) | Resolve competing journey steps within contact limits | Python |
| [Experiment exposure audit](skills/gtm-holdout-integrity/SKILL.md) | Find cross-arm accounts and hidden campaign overlap | Python |
| [Holdout contribution bounds](skills/gtm-campaign-margin/SKILL.md) | Bound campaign contribution after returns and delivery costs | Python |

`python -I -B -S gtm.py play journeys`

### Campaign allocation

Which combination fits the budget, approved assets, flight dates and contact limits?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Campaign flight feasibility](skills/gtm-flight-window/SKILL.md) | Check pacing limits after lead time and blackout days | Python |
| [Creative and destination clearance](skills/gtm-creative-clearance/SKILL.md) | Bind each placement to the reviewed asset and landing page | Python |
| [Cross-campaign contact pressure](skills/gtm-audience-pressure/SKILL.md) | Count shared recipients against one contact allowance | Python |
| [Campaign package allocation](skills/gtm-campaign-portfolio/SKILL.md) | Compare indivisible campaign bundles under one budget | Python |

`python -I -B -S gtm.py play placements`

### Conversion correction review

Which changes justify reopening a reported conversion, and what remains outside the attribution window?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Conversion event deduplication](skills/gtm-conversion-receipts/SKILL.md) | Collapse matching deliveries by source and event ID | Python |
| [Touchpoint eligibility at close](skills/gtm-touch-window/SKILL.md) | Reconstruct last eligible touch from dated evidence | Python |
| [Conversion revision ledger](skills/gtm-conversion-revisions/SKILL.md) | Replay replacements and retractions against original value | Python |
| [Closed-period adjustment review](skills/gtm-report-reopening/SKILL.md) | Triage material corrections against a frozen report | Python |

`python -I -B -S gtm.py play adjustments`

## CRM & pipeline · 24

### Inbound response and routing

Is the problem service coverage, permission, or lack of an eligible owner?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Contact preference review](skills/gtm-contact-eligibility/SKILL.md) | Reconcile permission evidence and suppression by purpose | Python |
| [Lead response clock](skills/gtm-lead-response/SKILL.md) | Measure staffed minutes to the first human response | Python |
| [Outbound sequence health](skills/gtm-sequence-health/SKILL.md) | Find recipient collisions and delivery risk in a sequence | Python |
| [Territory routing audit](skills/gtm-route-audit/SKILL.md) | Route qualified accounts under capacity and ownership | Python |

`python -I -B -S gtm.py play inbound`

### Buying committee review

What can the team substantiate, and is another question worth the delay?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Motive brief](skills/gtm-motive-brief/SKILL.md) | Challenge rival buyer and seller explanations | Python |
| [Buying group coverage](skills/gtm-buying-group/SKILL.md) | Find missing signers and overextended champions | Python |
| [Commercial claim review](skills/gtm-claim-review/SKILL.md) | Catch unsupported claims before a draft leaves the desk | Python |
| [Minimum useful question](skills/gtm-question-plan/SKILL.md) | Find a permitted question worth the time it costs | Node.js |

`python -I -B -S gtm.py play discovery`

### Pipeline and forecast

How much coverage is reliable when close dates or labels change?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Opportunity stage evidence](skills/gtm-stage-integrity/SKILL.md) | Check exit criteria, stale stages and dated next steps | Python |
| [Pipeline bridge](skills/gtm-pipeline-bridge/SKILL.md) | Reconcile two CRM snapshots down to the deal | Python |
| [Pipeline coverage stress test](skills/gtm-pipeline-coverage/SKILL.md) | Stress remaining target against timing and deal concentration | Python |
| [Forecast audit](skills/gtm-forecast-audit/SKILL.md) | Bound forecast error when outcomes are incomplete | Python |

`python -I -B -S gtm.py play pipeline`

### CRM cutover

Can the destination be reconciled without replaying an uncertain change?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [CRM data quality](skills/gtm-data-quality/SKILL.md) | Rank CRM defects by affected accounts and exposure | Python |
| [CRM migration planner](skills/gtm-crm-migration/SKILL.md) | Preview creates, protected fields and reversible changes | Python |
| [Event delivery recovery](skills/gtm-event-delivery/SKILL.md) | Recover a checkpoint without replaying an uncertain write | Python |
| [Migration readback](skills/gtm-migration-parity/SKILL.md) | Trace equal-total swaps and unsafe permission changes | Python |

`python -I -B -S gtm.py play migration`

### Territory and forecast review

Which leads lose service and what evidence supports the period forecast?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Routing and territory simulator](skills/gtm-routing-simulation/SKILL.md) | Compare assignments under two maps and staffing plans | Python |
| [Deal momentum](skills/gtm-deal-momentum/SKILL.md) | Separate recent buyer evidence from seller activity | Python |
| [Warehouse grain audit](skills/gtm-warehouse-grain/SKILL.md) | Catch SCD fanout and missing matches before aggregation | Python |
| [Forecast scenarios](skills/gtm-forecast-scenarios/SKILL.md) | Bound the target gap with cutoff-safe stage cohorts | Python |

`python -I -B -S gtm.py play planning`

### Inbound response coverage

Which requests can the team review before their business-time deadlines?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Inbound receipt lag](skills/gtm-receipt-lag/SKILL.md) | Separate form occurrence from first visible receipt | Python |
| [Business-time service deadlines](skills/gtm-business-clock/SKILL.md) | Compute response deadlines across breaks and closed shifts | Python |
| [Owner acceptance history](skills/gtm-owner-acceptance/SKILL.md) | Keep the prior owner until a handoff is acknowledged | Python |
| [Response review scheduling](skills/gtm-deadline-queue/SKILL.md) | Schedule one queue against individual working deadlines | Python |

`python -I -B -S gtm.py play intake`

## Forecast & finance · 25

### Quote to commission

Does the proposed credit trace to the signed revision?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Quote margin and approval review](skills/gtm-deal-desk/SKILL.md) | Check discount and margin exceptions on each quote | Python |
| [Signed order handoff](skills/gtm-booking-handoff/SKILL.md) | Match won deals to signed order lines and owners | Python |
| [Partner registration and credit](skills/gtm-partner-credit/SKILL.md) | Reconcile partner claims without double crediting a deal | Python |
| [Commission statement review](skills/gtm-compensation-check/SKILL.md) | Audit marginal accelerators and reversal true-ups | Python |

`python -I -B -S gtm.py play commercial`

### Month-end close

Which balances and movements can be explained without netting away individual errors?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Billing schedule reconciliation](skills/gtm-invoice-reconciliation/SKILL.md) | Trace billed amounts and credits to each scheduled line | Python |
| [Receivables and unapplied cash](skills/gtm-collections-aging/SKILL.md) | Age open invoices without losing unapplied receipts | Python |
| [Metric definition bridge](skills/gtm-metric-contract/SKILL.md) | Separate performance movement from a metric definition change | Python |
| [Recurring revenue waterfall](skills/gtm-recurring-bridge/SKILL.md) | Reconcile recurring revenue and retention at customer grain | Python |

`python -I -B -S gtm.py play close`

### Activation to renewal

What needs service, measurement or contract review before an expansion conversation?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Trial activation review](skills/gtm-product-activation/SKILL.md) | Check ordered activation milestones without penalizing new trials | Python |
| [Implementation dependency review](skills/gtm-onboarding-risk/SKILL.md) | Find overdue dependencies before a customer launch | Python |
| [Renewal notice calendar](skills/gtm-renewal-calendar/SKILL.md) | Find notice deadlines against the current contract version | Python |
| [Renewal triage](skills/gtm-renewal-triage/SKILL.md) | Separate adoption change from broken telemetry | Python |
| [Expansion readiness](skills/gtm-expansion-signals/SKILL.md) | Separate sustained seat pressure from service exceptions | Python |

`python -I -B -S gtm.py play retention`

### Workflow economics

How much of the old workload, queue and operating cost remains?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Cost of a complete review](skills/gtm-effort-budget/SKILL.md) | Separate setup, active labor and waiting on every request | Python |
| [Shift coverage simulator](skills/gtm-staffing-queue/SKILL.md) | Replay a priority queue against actual shift windows | Python |
| [Rework by root cause](skills/gtm-rework-drivers/SKILL.md) | Trace repair time to a single cause without multiplying tickets | Python |
| [Automation break-even](skills/gtm-automation-payback/SKILL.md) | Price the work that remains after automation | Python |

`python -I -B -S gtm.py play economics`

### Subscription economics

Which subscription amounts are defensible and which balances still need evidence?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Contract ramp and proration](skills/gtm-contract-ramp/SKILL.md) | Rebuild a monthly charge across mid-period price changes | Python |
| [Service credit review](skills/gtm-service-credits/SKILL.md) | Measure overlapping outages once before pricing credits | Python |
| [Payment recovery queue](skills/gtm-payment-recovery/SKILL.md) | Separate settled cash, pending attempts and disputed balances | Python |
| [Acquisition payback cohorts](skills/gtm-cohort-payback/SKILL.md) | Check whether contribution still covers acquisition after refunds | Python |

`python -I -B -S gtm.py play subscriptions`

### Forecast reconstruction

Which published forecast lines can be reproduced using only evidence available at the meeting?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [CRM version as of a meeting](skills/gtm-crm-vintage/SKILL.md) | Recover only the CRM changes visible at forecast time | Python |
| [Exchange rates at forecast close](skills/gtm-rate-vintage/SKILL.md) | Revalue a forecast with the last visible rate at close | Python |
| [Forecast period inclusion](skills/gtm-forecast-inclusion/SKILL.md) | Check stage, confidence and fiscal boundaries at close | Python |
| [Forecast hindsight review](skills/gtm-hindsight-check/SKILL.md) | Find published figures that rely on later CRM evidence | Python |

`python -I -B -S gtm.py play vintages`

## Data & delivery · 11

### Revenue data incident

Where is the earliest trustworthy point in the data flow?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Account identity exceptions](skills/gtm-identity-review/SKILL.md) | Flag conflicting site and CRM identity mappings | Python |
| [CRM sync replay](skills/gtm-sync-replay/SKILL.md) | Detect gaps, replayed changes and unsafe resurrection | Python |
| [Revenue data readiness](skills/gtm-data-freshness/SKILL.md) | Check upstream watermarks and reconcile downstream dependencies | Python |

`python -I -B -S gtm.py play reliability`

### Warehouse repair

Which data can be trusted and which partition requires a controlled rebuild?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Downstream schema impact](skills/gtm-schema-impact/SKILL.md) | Trace a field change to the affected revenue reports | Python |
| [Revenue partition health](skills/gtm-partition-health/SKILL.md) | Detect missing slices and unusual volumes by weekday | Python |
| [Late revenue restatement](skills/gtm-late-arrivals/SKILL.md) | Compare an immutable close with later event evidence | Python |
| [Backfill window planner](skills/gtm-backfill-budget/SKILL.md) | Order partition repairs within a time and credit budget | Python |

`python -I -B -S gtm.py play backfills`

### Fulfillment and weekly reporting

Which operating lanes have a complete, comparable weekly result?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Shipments and service obligations](skills/gtm-shipment-grain/SKILL.md) | Reconcile split shipments against promised quantities | Python |
| [Receipt and reversal reconciliation](skills/gtm-settlement-links/SKILL.md) | Pair reversals to receipts without mixing currencies | Python |
| [Weekly queue definition bridge](skills/gtm-queue-bridge/SKILL.md) | Separate a measurement change from a smaller queue | Python |
| [Operating feed closure](skills/gtm-feed-closure/SKILL.md) | Check each required partition before closing a week | Python |

`python -I -B -S gtm.py play dispatches`

## Deal desk & coverage · 16

### Capacity and experiment design

Is there a feasible pilot, and what would justify a wider change?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Territory workload and ramp](skills/gtm-territory-capacity/SKILL.md) | Compare ramp-adjusted seats to account service demand | Python |
| [Declined work review](skills/gtm-reopen-review/SKILL.md) | Price a change that could reopen declined work | Python |
| [Pilot pairing](skills/gtm-pilot-pairs/SKILL.md) | Match comparable teams before a revenue experiment | Python |
| [Policy experiment review](skills/gtm-policy-review/SKILL.md) | Check support and uncertainty before promoting a policy | Node.js |

`python -I -B -S gtm.py play capacity`

### Specialist scheduling

Which eligible assignments protect outstanding commitments, and what does keeping old choices cost?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Technical demo eligibility](skills/gtm-demo-fit/SKILL.md) | Match skills, regions and uninterrupted demo time | Python |
| [Booking obligation reconciliation](skills/gtm-slot-obligations/SKILL.md) | Protect held slots until a matching release arrives | Python |
| [Presales contribution by route](skills/gtm-demo-margin/SKILL.md) | Rebuild route value after prep, delivery and travel | Python |
| [Specialist slot matching](skills/gtm-specialist-matching/SKILL.md) | Price a greedy choice and the cost of keeping approvals | Python |

`python -I -B -S gtm.py play presales`

### Renewal concessions

Which concessions protect the portfolio if the optimistic take-up assumptions fail?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Renewal price guardrails](skills/gtm-concession-policy/SKILL.md) | Check the right price phase, authority and margin floor | Python |
| [Renewal offer economics](skills/gtm-renewal-uplift/SKILL.md) | Price the discount given to accounts that would stay | Python |
| [Renewal forecast reconciliation](skills/gtm-renewal-exposure/SKILL.md) | Bridge recurring exposure to the current renewal book | Python |
| [Retention portfolio stress test](skills/gtm-retention-portfolio/SKILL.md) | Compare the best weighted offer set with the best downside | Python |

`python -I -B -S gtm.py play concessions`

### Discovery under a deadline

When is a clarification worthwhile and still permitted at the response deadline?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Clarification deadline map](skills/gtm-response-window/SKILL.md) | Find which options survive a clarification delay | Python |
| [Clarification permission at use and reply](skills/gtm-purpose-permission/SKILL.md) | Recheck purpose, scope and withdrawal on both clocks | Python |
| [Clarification value under silence](skills/gtm-clarification-value/SKILL.md) | Compare the mean, guaranteed floor and no-question option | Python |
| [Response evidence review](skills/gtm-reply-evidence/SKILL.md) | Bind a simulated reply to the right terms and question | Python |

`python -I -B -S gtm.py play clarifications`

## Research & enablement · 16

### Account research triage

Which accounts have fresh, independent evidence worth the available research minutes?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Account and site resolution](skills/gtm-site-resolution/SKILL.md) | Check which CRM site a source actually supports | Python |
| [Research source refresh](skills/gtm-source-refresh/SKILL.md) | Separate a source change from a parser change or failed read | Python |
| [Independent signal corroboration](skills/gtm-signal-lineage/SKILL.md) | Count evidence origins and surface conflicting reports | Python |
| [Research time allocation](skills/gtm-research-queue/SKILL.md) | Fit independent account investigations into a fixed time budget | Python |

`python -I -B -S gtm.py play research`

### Product claims and localization

Which claims survive rollout restrictions, numeric review and reuse across derivative content?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Feature rollout eligibility](skills/gtm-feature-scope/SKILL.md) | Check the plan, market and rollout bucket behind a feature claim | Python |
| [Claim arithmetic and denominators](skills/gtm-claim-math/SKILL.md) | Check a stated percentage change against its numerator, base and unit | Python |
| [Localized claim parity](skills/gtm-localization-parity/SKILL.md) | Compare localized proof points with the approved number, revision and audience | Python |
| [Derivative content impact](skills/gtm-content-lineage/SKILL.md) | Trace an outdated product claim through its live and draft descendants | Python |

`python -I -B -S gtm.py play positioning`

### Sales enablement evidence

Can the current reader cite a source, and can an earlier answer be reused?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Current playbook edition](skills/gtm-edition-selection/SKILL.md) | Select the newest effective edition known at the review date | Python |
| [Exact quotation anchor](skills/gtm-quote-anchor/SKILL.md) | Verify a complete sentence against a specific source and Unicode range | Python |
| [Reader and purpose check](skills/gtm-reader-access/SKILL.md) | Recheck a reader’s work, workspace and purpose at citation time | Python |
| [Answer reuse and invalidation](skills/gtm-answer-reuse/SKILL.md) | Distinguish a changed question, body, parser or reader from a reusable draft | Python |

`python -I -B -S gtm.py play enablement`

### Customer reference selection

Which reference requests have a suitable advocate with current permission, outcome evidence and remaining capacity?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Customer proof permissions](skills/gtm-reference-rights/SKILL.md) | Check permission for a specific story, market, audience and channel | Python |
| [Customer outcome comparability](skills/gtm-outcome-basis/SKILL.md) | Normalize effort per completed task and flag changes in how it was measured | Python |
| [Buyer and reference matching](skills/gtm-reference-fit/SKILL.md) | Match buyer needs to relevant customer stories without assigning an advocate twice | Python |
| [Advocate contact capacity](skills/gtm-advocate-load/SKILL.md) | Protect advocates from overlapping requests and repeated contact | Python |

`python -I -B -S gtm.py play references`

## Buyer replies · 5

Use the [mixed reply exercise](docs/reply-guides.md). It has no automated scoring.

### Follow the evidence

Which statements still have support?

| Skill | Why to use it | Run with |
| --- | --- | --- |
| [Mixed reply triage](skills/gtm-reply-triage/SKILL.md) | Preserve a price request, support need and campaign opt-out in the same reply. | Human review |
| [Deal field suggestions](skills/gtm-deal-suggestions/SKILL.md) | Separate a supported CRM property change from a guess or an outdated message. | Human review |
| [Plan fit](skills/gtm-plan-fit/SKILL.md) | Check a proposed product tier against the corrected quantity, features and dated price. | Human review |
| [Campaign diagnosis](skills/gtm-campaign-diagnosis/SKILL.md) | Explain why two campaigns with equal reply rates can produce different qualified demand. | Human review |
| [Reviewer calibration](skills/gtm-review-calibration/SKILL.md) | Compare independent decisions and record the disagreements that need adjudication. | Human review |
