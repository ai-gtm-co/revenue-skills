# 116 independent reviews

[Library home](../README.md) · [Workbench](workbench.html) · [Workflow templates](../workflows/patterns.md) · [Warehouse dictionary](../warehouse/README.md)

Choose the decision below. The first link in each row opens the skill. **Inputs** defines the source rows. **Schema** opens the machine-readable contract where available. **Result** shows the exact saved report. Run each example from the repository root.

## Find a starting point

| Area | Skills | First decision |
| --- | --- | --- |
| [CRM migration and data quality](#crm-migration-and-data-quality) | 8 | Trace an account across systems. Compare business keys, expected populations and the actual destination before accepting a cutover. |
| [Lead routing and response](#lead-routing-and-response) | 12 | Identify the owner at the decision time. Apply eligibility, receipt delay and available minutes before allocating work. |
| [Revenue intelligence and forecasting](#revenue-intelligence-and-forecasting) | 9 | Rebuild a past forecast from records and rates known then. Keep current momentum and pipeline coverage separate from later outcome data. |
| [Demand and acquisition](#demand-and-acquisition) | 11 | Decide which signals qualify, how much research is worth doing and which acquisition outcomes belong to a cohort. |
| [Marketing automation](#marketing-automation) | 16 | Start with consent and journey collisions. Follow an eligible touch to a conversion, then reconcile any correction after close. |
| [Deals and retention](#deals-and-retention) | 13 | Check concessions and specialist capacity before committing. Then compare renewal exposure and the value of a feasible retention portfolio. |
| [Billing and fulfillment](#billing-and-fulfillment) | 14 | Carry the booking into the invoice, payment and service registers. Check the weekly headline against open obligations and late corrections. |
| [Warehouse and operations](#warehouse-and-operations) | 10 | Set the grain and definition first. Check partitions and late arrivals before allocating a backfill or estimating savings from automation. |
| [Claims and reference rights](#claims-and-reference-rights) | 12 | Check feature availability, wording, cited editions, reader access and reference permissions before reusing a claim. |
| [Specialized reviews](#specialized-reviews) | 11 | Reconcile a pipeline, test a policy, prepare a brief or compare an earlier decision. These examples use their own file formats. |

## Reviews with keyed source controls

The following 105 skills use closed input schemas. Each folder includes a fictional case, a missing-row case and a repaired case. Start with **Result** to see what the runner reports. Then compare the two inputs in a local copy. The following example uses CRM data quality.

```sh
python -I -B -S skills/gtm-data-quality/scripts/run.py --demo
python -I -B -S skills/gtm-data-quality/scripts/run.py skills/gtm-data-quality/examples/hold.json
python -I -B -S skills/gtm-data-quality/scripts/run.py skills/gtm-data-quality/examples/repaired.json
```

Compare [the saved result](../checks/gtm-data-quality.json) with [the original rows](../skills/gtm-data-quality/examples/input.json). The currency is USD. These amounts are stored in cents.

| Input | Held records | Amount at risk | Meaning |
| --- | --- | --- | --- |
| Example | 2 | $470.00 | A4 contributes $220.00 and A5 contributes $250.00. Count each record once even if it failed several rules. |
| [Missing row](../skills/gtm-data-quality/examples/hold.json) | Unknown | Unknown | `POPULATION_MISMATCH` withholds the measurements. Reconcile the population first. |
| [Repaired](../skills/gtm-data-quality/examples/repaired.json) | 0 | $0.00 | `REVIEW` returns the complete case for a human decision. |

Keep the expected row register independent of the export. Add `--aggregate` to omit row-level details. Aggregate values can still be sensitive.

For a multi-step review, choose one of [29 playbooks](../workflows/plays.json) or open the [linked cases](../workflows/reviews.md). A successful step does not transfer permission to act on another system.

### CRM migration and data quality

Trace an account across systems. Compare business keys, expected populations and the actual destination before accepting a cutover.

| Skill | Contract | Runnable example | Receipt and terms |
| --- | --- | --- | --- |
| [Account identity exceptions](../skills/gtm-identity-review/SKILL.md) | [Inputs](../skills/gtm-identity-review/references/input.md) · [Schema](../skills/gtm-identity-review/references/input.schema.json) | `python -I -B -S skills/gtm-identity-review/scripts/run.py --demo` | [Result](../checks/gtm-identity-review.json) · [Private](../skills/gtm-identity-review/LICENSE) |
| [CRM data quality](../skills/gtm-data-quality/SKILL.md) | [Inputs](../skills/gtm-data-quality/references/input.md) · [Schema](../skills/gtm-data-quality/references/input.schema.json) | `python -I -B -S skills/gtm-data-quality/scripts/run.py --demo` | [Result](../checks/gtm-data-quality.json) · [Private](../skills/gtm-data-quality/LICENSE) |
| [CRM migration planner](../skills/gtm-crm-migration/SKILL.md) | [Inputs](../skills/gtm-crm-migration/references/input.md) · [Schema](../skills/gtm-crm-migration/references/input.schema.json) | `python -I -B -S skills/gtm-crm-migration/scripts/run.py --demo` | [Result](../checks/gtm-crm-migration.json) · [Private](../skills/gtm-crm-migration/LICENSE) |
| [Migration readback](../skills/gtm-migration-parity/SKILL.md) | [Inputs](../skills/gtm-migration-parity/references/input.md) · [Schema](../skills/gtm-migration-parity/references/input.schema.json) | `python -I -B -S skills/gtm-migration-parity/scripts/run.py --demo` | [Result](../checks/gtm-migration-parity.json) · [Private](../skills/gtm-migration-parity/LICENSE) |
| [Account and site resolution](../skills/gtm-site-resolution/SKILL.md) | [Inputs](../skills/gtm-site-resolution/references/input.md) · [Schema](../skills/gtm-site-resolution/references/input.schema.json) | `python -I -B -S skills/gtm-site-resolution/scripts/run.py --demo` | [Result](../checks/gtm-site-resolution.json) · [Private](../skills/gtm-site-resolution/LICENSE) |
| [Revenue data readiness](../skills/gtm-data-freshness/SKILL.md) | [Inputs](../skills/gtm-data-freshness/references/input.md) · [Schema](../skills/gtm-data-freshness/references/input.schema.json) | `python -I -B -S skills/gtm-data-freshness/scripts/run.py --demo` | [Result](../checks/gtm-data-freshness.json) · [Private](../skills/gtm-data-freshness/LICENSE) |
| [CRM sync replay](../skills/gtm-sync-replay/SKILL.md) | [Inputs](../skills/gtm-sync-replay/references/input.md) · [Schema](../skills/gtm-sync-replay/references/input.schema.json) | `python -I -B -S skills/gtm-sync-replay/scripts/run.py --demo` | [Result](../checks/gtm-sync-replay.json) · [Private](../skills/gtm-sync-replay/LICENSE) |
| [Event delivery recovery](../skills/gtm-event-delivery/SKILL.md) | [Inputs](../skills/gtm-event-delivery/references/input.md) · [Schema](../skills/gtm-event-delivery/references/input.schema.json) | `python -I -B -S skills/gtm-event-delivery/scripts/run.py --demo` | [Result](../checks/gtm-event-delivery.json) · [Private](../skills/gtm-event-delivery/LICENSE) |

[Back to the directory](#find-a-starting-point)

### Lead routing and response

Identify the owner at the decision time. Apply eligibility, receipt delay and available minutes before allocating work.

| Skill | Contract | Runnable example | Receipt and terms |
| --- | --- | --- | --- |
| [Lead response clock](../skills/gtm-lead-response/SKILL.md) | [Inputs](../skills/gtm-lead-response/references/input.md) · [Schema](../skills/gtm-lead-response/references/input.schema.json) | `python -I -B -S skills/gtm-lead-response/scripts/run.py --demo` | [Result](../checks/gtm-lead-response.json) · [Private](../skills/gtm-lead-response/LICENSE) |
| [Territory workload and ramp](../skills/gtm-territory-capacity/SKILL.md) | [Inputs](../skills/gtm-territory-capacity/references/input.md) · [Schema](../skills/gtm-territory-capacity/references/input.schema.json) | `python -I -B -S skills/gtm-territory-capacity/scripts/run.py --demo` | [Result](../checks/gtm-territory-capacity.json) · [Private](../skills/gtm-territory-capacity/LICENSE) |
| [Routing and territory simulator](../skills/gtm-routing-simulation/SKILL.md) | [Inputs](../skills/gtm-routing-simulation/references/input.md) · [Schema](../skills/gtm-routing-simulation/references/input.schema.json) | `python -I -B -S skills/gtm-routing-simulation/scripts/run.py --demo` | [Result](../checks/gtm-routing-simulation.json) · [Private](../skills/gtm-routing-simulation/LICENSE) |
| [Assignment handoff](../skills/gtm-assignment-handoff/SKILL.md) | [Inputs](../skills/gtm-assignment-handoff/references/input.md) · [Schema](../skills/gtm-assignment-handoff/references/input.schema.json) | `python -I -B -S skills/gtm-assignment-handoff/scripts/run.py --demo` | [Result](../checks/gtm-assignment-handoff.json) · [Private](../skills/gtm-assignment-handoff/LICENSE) |
| [Clarification deadline map](../skills/gtm-response-window/SKILL.md) | [Inputs](../skills/gtm-response-window/references/input.md) · [Schema](../skills/gtm-response-window/references/input.schema.json) | `python -I -B -S skills/gtm-response-window/scripts/run.py --demo` | [Result](../checks/gtm-response-window.json) · [Private](../skills/gtm-response-window/LICENSE) |
| [Clarification permission at use and reply](../skills/gtm-purpose-permission/SKILL.md) | [Inputs](../skills/gtm-purpose-permission/references/input.md) · [Schema](../skills/gtm-purpose-permission/references/input.schema.json) | `python -I -B -S skills/gtm-purpose-permission/scripts/run.py --demo` | [Result](../checks/gtm-purpose-permission.json) · [Private](../skills/gtm-purpose-permission/LICENSE) |
| [Clarification value under silence](../skills/gtm-clarification-value/SKILL.md) | [Inputs](../skills/gtm-clarification-value/references/input.md) · [Schema](../skills/gtm-clarification-value/references/input.schema.json) | `python -I -B -S skills/gtm-clarification-value/scripts/run.py --demo` | [Result](../checks/gtm-clarification-value.json) · [Private](../skills/gtm-clarification-value/LICENSE) |
| [Response evidence review](../skills/gtm-reply-evidence/SKILL.md) | [Inputs](../skills/gtm-reply-evidence/references/input.md) · [Schema](../skills/gtm-reply-evidence/references/input.schema.json) | `python -I -B -S skills/gtm-reply-evidence/scripts/run.py --demo` | [Result](../checks/gtm-reply-evidence.json) · [Private](../skills/gtm-reply-evidence/LICENSE) |
| [Inbound receipt lag](../skills/gtm-receipt-lag/SKILL.md) | [Inputs](../skills/gtm-receipt-lag/references/input.md) · [Schema](../skills/gtm-receipt-lag/references/input.schema.json) | `python -I -B -S skills/gtm-receipt-lag/scripts/run.py --demo` | [Result](../checks/gtm-receipt-lag.json) · [Private](../skills/gtm-receipt-lag/LICENSE) |
| [Business-time service deadlines](../skills/gtm-business-clock/SKILL.md) | [Inputs](../skills/gtm-business-clock/references/input.md) · [Schema](../skills/gtm-business-clock/references/input.schema.json) | `python -I -B -S skills/gtm-business-clock/scripts/run.py --demo` | [Result](../checks/gtm-business-clock.json) · [Private](../skills/gtm-business-clock/LICENSE) |
| [Owner acceptance history](../skills/gtm-owner-acceptance/SKILL.md) | [Inputs](../skills/gtm-owner-acceptance/references/input.md) · [Schema](../skills/gtm-owner-acceptance/references/input.schema.json) | `python -I -B -S skills/gtm-owner-acceptance/scripts/run.py --demo` | [Result](../checks/gtm-owner-acceptance.json) · [Private](../skills/gtm-owner-acceptance/LICENSE) |
| [Response review scheduling](../skills/gtm-deadline-queue/SKILL.md) | [Inputs](../skills/gtm-deadline-queue/references/input.md) · [Schema](../skills/gtm-deadline-queue/references/input.schema.json) | `python -I -B -S skills/gtm-deadline-queue/scripts/run.py --demo` | [Result](../checks/gtm-deadline-queue.json) · [Private](../skills/gtm-deadline-queue/LICENSE) |

[Back to the directory](#find-a-starting-point)

### Revenue intelligence and forecasting

Rebuild a past forecast from records and rates known then. Keep current momentum and pipeline coverage separate from later outcome data.

| Skill | Contract | Runnable example | Receipt and terms |
| --- | --- | --- | --- |
| [Opportunity stage evidence](../skills/gtm-stage-integrity/SKILL.md) | [Inputs](../skills/gtm-stage-integrity/references/input.md) · [Schema](../skills/gtm-stage-integrity/references/input.schema.json) | `python -I -B -S skills/gtm-stage-integrity/scripts/run.py --demo` | [Result](../checks/gtm-stage-integrity.json) · [Private](../skills/gtm-stage-integrity/LICENSE) |
| [Pipeline coverage stress test](../skills/gtm-pipeline-coverage/SKILL.md) | [Inputs](../skills/gtm-pipeline-coverage/references/input.md) · [Schema](../skills/gtm-pipeline-coverage/references/input.schema.json) | `python -I -B -S skills/gtm-pipeline-coverage/scripts/run.py --demo` | [Result](../checks/gtm-pipeline-coverage.json) · [Private](../skills/gtm-pipeline-coverage/LICENSE) |
| [Deal momentum](../skills/gtm-deal-momentum/SKILL.md) | [Inputs](../skills/gtm-deal-momentum/references/input.md) · [Schema](../skills/gtm-deal-momentum/references/input.schema.json) | `python -I -B -S skills/gtm-deal-momentum/scripts/run.py --demo` | [Result](../checks/gtm-deal-momentum.json) · [Private](../skills/gtm-deal-momentum/LICENSE) |
| [Forecast scenarios](../skills/gtm-forecast-scenarios/SKILL.md) | [Inputs](../skills/gtm-forecast-scenarios/references/input.md) · [Schema](../skills/gtm-forecast-scenarios/references/input.schema.json) | `python -I -B -S skills/gtm-forecast-scenarios/scripts/run.py --demo` | [Result](../checks/gtm-forecast-scenarios.json) · [Private](../skills/gtm-forecast-scenarios/LICENSE) |
| [Rolling forecast backtest](../skills/gtm-forecast-backtest/SKILL.md) | [Inputs](../skills/gtm-forecast-backtest/references/input.md) · [Schema](../skills/gtm-forecast-backtest/references/input.schema.json) | `python -I -B -S skills/gtm-forecast-backtest/scripts/run.py --demo` | [Result](../checks/gtm-forecast-backtest.json) · [Private](../skills/gtm-forecast-backtest/LICENSE) |
| [CRM version as of a meeting](../skills/gtm-crm-vintage/SKILL.md) | [Inputs](../skills/gtm-crm-vintage/references/input.md) · [Schema](../skills/gtm-crm-vintage/references/input.schema.json) | `python -I -B -S skills/gtm-crm-vintage/scripts/run.py --demo` | [Result](../checks/gtm-crm-vintage.json) · [Private](../skills/gtm-crm-vintage/LICENSE) |
| [Exchange rates at forecast close](../skills/gtm-rate-vintage/SKILL.md) | [Inputs](../skills/gtm-rate-vintage/references/input.md) · [Schema](../skills/gtm-rate-vintage/references/input.schema.json) | `python -I -B -S skills/gtm-rate-vintage/scripts/run.py --demo` | [Result](../checks/gtm-rate-vintage.json) · [Private](../skills/gtm-rate-vintage/LICENSE) |
| [Forecast period inclusion](../skills/gtm-forecast-inclusion/SKILL.md) | [Inputs](../skills/gtm-forecast-inclusion/references/input.md) · [Schema](../skills/gtm-forecast-inclusion/references/input.schema.json) | `python -I -B -S skills/gtm-forecast-inclusion/scripts/run.py --demo` | [Result](../checks/gtm-forecast-inclusion.json) · [Private](../skills/gtm-forecast-inclusion/LICENSE) |
| [Forecast hindsight review](../skills/gtm-hindsight-check/SKILL.md) | [Inputs](../skills/gtm-hindsight-check/references/input.md) · [Schema](../skills/gtm-hindsight-check/references/input.schema.json) | `python -I -B -S skills/gtm-hindsight-check/scripts/run.py --demo` | [Result](../checks/gtm-hindsight-check.json) · [Private](../skills/gtm-hindsight-check/LICENSE) |

[Back to the directory](#find-a-starting-point)

### Demand and acquisition

Decide which signals qualify, how much research is worth doing and which acquisition outcomes belong to a cohort.

| Skill | Contract | Runnable example | Receipt and terms |
| --- | --- | --- | --- |
| [Account fit review](../skills/gtm-segment-fit/SKILL.md) | [Inputs](../skills/gtm-segment-fit/references/input.md) · [Schema](../skills/gtm-segment-fit/references/input.schema.json) | `python -I -B -S skills/gtm-segment-fit/scripts/run.py --demo` | [Result](../checks/gtm-segment-fit.json) · [Private](../skills/gtm-segment-fit/LICENSE) |
| [Acquisition cost by cohort](../skills/gtm-spend-efficiency/SKILL.md) | [Inputs](../skills/gtm-spend-efficiency/references/input.md) · [Schema](../skills/gtm-spend-efficiency/references/input.schema.json) | `python -I -B -S skills/gtm-spend-efficiency/scripts/run.py --demo` | [Result](../checks/gtm-spend-efficiency.json) · [Private](../skills/gtm-spend-efficiency/LICENSE) |
| [Outbound sequence health](../skills/gtm-sequence-health/SKILL.md) | [Inputs](../skills/gtm-sequence-health/references/input.md) · [Schema](../skills/gtm-sequence-health/references/input.schema.json) | `python -I -B -S skills/gtm-sequence-health/scripts/run.py --demo` | [Result](../checks/gtm-sequence-health.json) · [Private](../skills/gtm-sequence-health/LICENSE) |
| [Trial activation review](../skills/gtm-product-activation/SKILL.md) | [Inputs](../skills/gtm-product-activation/references/input.md) · [Schema](../skills/gtm-product-activation/references/input.schema.json) | `python -I -B -S skills/gtm-product-activation/scripts/run.py --demo` | [Result](../checks/gtm-product-activation.json) · [Private](../skills/gtm-product-activation/LICENSE) |
| [Funnel conversion by entry cohort](../skills/gtm-funnel-cohorts/SKILL.md) | [Inputs](../skills/gtm-funnel-cohorts/references/input.md) · [Schema](../skills/gtm-funnel-cohorts/references/input.schema.json) | `python -I -B -S skills/gtm-funnel-cohorts/scripts/run.py --demo` | [Result](../checks/gtm-funnel-cohorts.json) · [Private](../skills/gtm-funnel-cohorts/LICENSE) |
| [Commercial evidence expiry](../skills/gtm-evidence-expiry/SKILL.md) | [Inputs](../skills/gtm-evidence-expiry/references/input.md) · [Schema](../skills/gtm-evidence-expiry/references/input.schema.json) | `python -I -B -S skills/gtm-evidence-expiry/scripts/run.py --demo` | [Result](../checks/gtm-evidence-expiry.json) · [Private](../skills/gtm-evidence-expiry/LICENSE) |
| [Buying signal review](../skills/gtm-signal-review/SKILL.md) | [Inputs](../skills/gtm-signal-review/references/input.md) · [Schema](../skills/gtm-signal-review/references/input.schema.json) | `python -I -B -S skills/gtm-signal-review/scripts/run.py --demo` | [Result](../checks/gtm-signal-review.json) · [Private](../skills/gtm-signal-review/LICENSE) |
| [Enrichment budget planner](../skills/gtm-enrichment-plan/SKILL.md) | [Inputs](../skills/gtm-enrichment-plan/references/input.md) · [Schema](../skills/gtm-enrichment-plan/references/input.schema.json) | `python -I -B -S skills/gtm-enrichment-plan/scripts/run.py --demo` | [Result](../checks/gtm-enrichment-plan.json) · [Private](../skills/gtm-enrichment-plan/LICENSE) |
| [Research source refresh](../skills/gtm-source-refresh/SKILL.md) | [Inputs](../skills/gtm-source-refresh/references/input.md) · [Schema](../skills/gtm-source-refresh/references/input.schema.json) | `python -I -B -S skills/gtm-source-refresh/scripts/run.py --demo` | [Result](../checks/gtm-source-refresh.json) · [Private](../skills/gtm-source-refresh/LICENSE) |
| [Independent signal corroboration](../skills/gtm-signal-lineage/SKILL.md) | [Inputs](../skills/gtm-signal-lineage/references/input.md) · [Schema](../skills/gtm-signal-lineage/references/input.schema.json) | `python -I -B -S skills/gtm-signal-lineage/scripts/run.py --demo` | [Result](../checks/gtm-signal-lineage.json) · [Private](../skills/gtm-signal-lineage/LICENSE) |
| [Research time allocation](../skills/gtm-research-queue/SKILL.md) | [Inputs](../skills/gtm-research-queue/references/input.md) · [Schema](../skills/gtm-research-queue/references/input.schema.json) | `python -I -B -S skills/gtm-research-queue/scripts/run.py --demo` | [Result](../checks/gtm-research-queue.json) · [Private](../skills/gtm-research-queue/LICENSE) |

[Back to the directory](#find-a-starting-point)

### Marketing automation

Start with consent and journey collisions. Follow an eligible touch to a conversion, then reconcile any correction after close.

| Skill | Contract | Runnable example | Receipt and terms |
| --- | --- | --- | --- |
| [Campaign credit reconciliation](../skills/gtm-campaign-attribution/SKILL.md) | [Inputs](../skills/gtm-campaign-attribution/references/input.md) · [Schema](../skills/gtm-campaign-attribution/references/input.schema.json) | `python -I -B -S skills/gtm-campaign-attribution/scripts/run.py --demo` | [Result](../checks/gtm-campaign-attribution.json) · [Private](../skills/gtm-campaign-attribution/LICENSE) |
| [Contact preference review](../skills/gtm-contact-eligibility/SKILL.md) | [Inputs](../skills/gtm-contact-eligibility/references/input.md) · [Schema](../skills/gtm-contact-eligibility/references/input.schema.json) | `python -I -B -S skills/gtm-contact-eligibility/scripts/run.py --demo` | [Result](../checks/gtm-contact-eligibility.json) · [Private](../skills/gtm-contact-eligibility/LICENSE) |
| [Lifecycle journey simulator](../skills/gtm-lifecycle-journey/SKILL.md) | [Inputs](../skills/gtm-lifecycle-journey/references/input.md) · [Schema](../skills/gtm-lifecycle-journey/references/input.schema.json) | `python -I -B -S skills/gtm-lifecycle-journey/scripts/run.py --demo` | [Result](../checks/gtm-lifecycle-journey.json) · [Private](../skills/gtm-lifecycle-journey/LICENSE) |
| [Campaign holdout analysis](../skills/gtm-incrementality/SKILL.md) | [Inputs](../skills/gtm-incrementality/references/input.md) · [Schema](../skills/gtm-incrementality/references/input.schema.json) | `python -I -B -S skills/gtm-incrementality/scripts/run.py --demo` | [Result](../checks/gtm-incrementality.json) · [Private](../skills/gtm-incrementality/LICENSE) |
| [Audience change review](../skills/gtm-audience-transition/SKILL.md) | [Inputs](../skills/gtm-audience-transition/references/input.md) · [Schema](../skills/gtm-audience-transition/references/input.schema.json) | `python -I -B -S skills/gtm-audience-transition/scripts/run.py --demo` | [Result](../checks/gtm-audience-transition.json) · [Private](../skills/gtm-audience-transition/LICENSE) |
| [Cross-channel collision review](../skills/gtm-journey-collision/SKILL.md) | [Inputs](../skills/gtm-journey-collision/references/input.md) · [Schema](../skills/gtm-journey-collision/references/input.schema.json) | `python -I -B -S skills/gtm-journey-collision/scripts/run.py --demo` | [Result](../checks/gtm-journey-collision.json) · [Private](../skills/gtm-journey-collision/LICENSE) |
| [Experiment exposure audit](../skills/gtm-holdout-integrity/SKILL.md) | [Inputs](../skills/gtm-holdout-integrity/references/input.md) · [Schema](../skills/gtm-holdout-integrity/references/input.schema.json) | `python -I -B -S skills/gtm-holdout-integrity/scripts/run.py --demo` | [Result](../checks/gtm-holdout-integrity.json) · [Private](../skills/gtm-holdout-integrity/LICENSE) |
| [Holdout contribution bounds](../skills/gtm-campaign-margin/SKILL.md) | [Inputs](../skills/gtm-campaign-margin/references/input.md) · [Schema](../skills/gtm-campaign-margin/references/input.schema.json) | `python -I -B -S skills/gtm-campaign-margin/scripts/run.py --demo` | [Result](../checks/gtm-campaign-margin.json) · [Private](../skills/gtm-campaign-margin/LICENSE) |
| [Campaign flight feasibility](../skills/gtm-flight-window/SKILL.md) | [Inputs](../skills/gtm-flight-window/references/input.md) · [Schema](../skills/gtm-flight-window/references/input.schema.json) | `python -I -B -S skills/gtm-flight-window/scripts/run.py --demo` | [Result](../checks/gtm-flight-window.json) · [Private](../skills/gtm-flight-window/LICENSE) |
| [Creative and destination clearance](../skills/gtm-creative-clearance/SKILL.md) | [Inputs](../skills/gtm-creative-clearance/references/input.md) · [Schema](../skills/gtm-creative-clearance/references/input.schema.json) | `python -I -B -S skills/gtm-creative-clearance/scripts/run.py --demo` | [Result](../checks/gtm-creative-clearance.json) · [Private](../skills/gtm-creative-clearance/LICENSE) |
| [Cross-campaign contact pressure](../skills/gtm-audience-pressure/SKILL.md) | [Inputs](../skills/gtm-audience-pressure/references/input.md) · [Schema](../skills/gtm-audience-pressure/references/input.schema.json) | `python -I -B -S skills/gtm-audience-pressure/scripts/run.py --demo` | [Result](../checks/gtm-audience-pressure.json) · [Private](../skills/gtm-audience-pressure/LICENSE) |
| [Campaign package allocation](../skills/gtm-campaign-portfolio/SKILL.md) | [Inputs](../skills/gtm-campaign-portfolio/references/input.md) · [Schema](../skills/gtm-campaign-portfolio/references/input.schema.json) | `python -I -B -S skills/gtm-campaign-portfolio/scripts/run.py --demo` | [Result](../checks/gtm-campaign-portfolio.json) · [Private](../skills/gtm-campaign-portfolio/LICENSE) |
| [Conversion event deduplication](../skills/gtm-conversion-receipts/SKILL.md) | [Inputs](../skills/gtm-conversion-receipts/references/input.md) · [Schema](../skills/gtm-conversion-receipts/references/input.schema.json) | `python -I -B -S skills/gtm-conversion-receipts/scripts/run.py --demo` | [Result](../checks/gtm-conversion-receipts.json) · [Private](../skills/gtm-conversion-receipts/LICENSE) |
| [Touchpoint eligibility at close](../skills/gtm-touch-window/SKILL.md) | [Inputs](../skills/gtm-touch-window/references/input.md) · [Schema](../skills/gtm-touch-window/references/input.schema.json) | `python -I -B -S skills/gtm-touch-window/scripts/run.py --demo` | [Result](../checks/gtm-touch-window.json) · [Private](../skills/gtm-touch-window/LICENSE) |
| [Conversion revision ledger](../skills/gtm-conversion-revisions/SKILL.md) | [Inputs](../skills/gtm-conversion-revisions/references/input.md) · [Schema](../skills/gtm-conversion-revisions/references/input.schema.json) | `python -I -B -S skills/gtm-conversion-revisions/scripts/run.py --demo` | [Result](../checks/gtm-conversion-revisions.json) · [Private](../skills/gtm-conversion-revisions/LICENSE) |
| [Closed-period adjustment review](../skills/gtm-report-reopening/SKILL.md) | [Inputs](../skills/gtm-report-reopening/references/input.md) · [Schema](../skills/gtm-report-reopening/references/input.schema.json) | `python -I -B -S skills/gtm-report-reopening/scripts/run.py --demo` | [Result](../checks/gtm-report-reopening.json) · [Private](../skills/gtm-report-reopening/LICENSE) |

[Back to the directory](#find-a-starting-point)

### Deals and retention

Check concessions and specialist capacity before committing. Then compare renewal exposure and the value of a feasible retention portfolio.

| Skill | Contract | Runnable example | Receipt and terms |
| --- | --- | --- | --- |
| [Quote margin and approval review](../skills/gtm-deal-desk/SKILL.md) | [Inputs](../skills/gtm-deal-desk/references/input.md) · [Schema](../skills/gtm-deal-desk/references/input.schema.json) | `python -I -B -S skills/gtm-deal-desk/scripts/run.py --demo` | [Result](../checks/gtm-deal-desk.json) · [Private](../skills/gtm-deal-desk/LICENSE) |
| [Partner registration and credit](../skills/gtm-partner-credit/SKILL.md) | [Inputs](../skills/gtm-partner-credit/references/input.md) · [Schema](../skills/gtm-partner-credit/references/input.schema.json) | `python -I -B -S skills/gtm-partner-credit/scripts/run.py --demo` | [Result](../checks/gtm-partner-credit.json) · [Private](../skills/gtm-partner-credit/LICENSE) |
| [Implementation dependency review](../skills/gtm-onboarding-risk/SKILL.md) | [Inputs](../skills/gtm-onboarding-risk/references/input.md) · [Schema](../skills/gtm-onboarding-risk/references/input.schema.json) | `python -I -B -S skills/gtm-onboarding-risk/scripts/run.py --demo` | [Result](../checks/gtm-onboarding-risk.json) · [Private](../skills/gtm-onboarding-risk/LICENSE) |
| [Expansion readiness](../skills/gtm-expansion-signals/SKILL.md) | [Inputs](../skills/gtm-expansion-signals/references/input.md) · [Schema](../skills/gtm-expansion-signals/references/input.schema.json) | `python -I -B -S skills/gtm-expansion-signals/scripts/run.py --demo` | [Result](../checks/gtm-expansion-signals.json) · [Private](../skills/gtm-expansion-signals/LICENSE) |
| [Renewal notice calendar](../skills/gtm-renewal-calendar/SKILL.md) | [Inputs](../skills/gtm-renewal-calendar/references/input.md) · [Schema](../skills/gtm-renewal-calendar/references/input.schema.json) | `python -I -B -S skills/gtm-renewal-calendar/scripts/run.py --demo` | [Result](../checks/gtm-renewal-calendar.json) · [Private](../skills/gtm-renewal-calendar/LICENSE) |
| [Technical demo eligibility](../skills/gtm-demo-fit/SKILL.md) | [Inputs](../skills/gtm-demo-fit/references/input.md) · [Schema](../skills/gtm-demo-fit/references/input.schema.json) | `python -I -B -S skills/gtm-demo-fit/scripts/run.py --demo` | [Result](../checks/gtm-demo-fit.json) · [Private](../skills/gtm-demo-fit/LICENSE) |
| [Booking obligation reconciliation](../skills/gtm-slot-obligations/SKILL.md) | [Inputs](../skills/gtm-slot-obligations/references/input.md) · [Schema](../skills/gtm-slot-obligations/references/input.schema.json) | `python -I -B -S skills/gtm-slot-obligations/scripts/run.py --demo` | [Result](../checks/gtm-slot-obligations.json) · [Private](../skills/gtm-slot-obligations/LICENSE) |
| [Presales contribution by route](../skills/gtm-demo-margin/SKILL.md) | [Inputs](../skills/gtm-demo-margin/references/input.md) · [Schema](../skills/gtm-demo-margin/references/input.schema.json) | `python -I -B -S skills/gtm-demo-margin/scripts/run.py --demo` | [Result](../checks/gtm-demo-margin.json) · [Private](../skills/gtm-demo-margin/LICENSE) |
| [Specialist slot matching](../skills/gtm-specialist-matching/SKILL.md) | [Inputs](../skills/gtm-specialist-matching/references/input.md) · [Schema](../skills/gtm-specialist-matching/references/input.schema.json) | `python -I -B -S skills/gtm-specialist-matching/scripts/run.py --demo` | [Result](../checks/gtm-specialist-matching.json) · [Private](../skills/gtm-specialist-matching/LICENSE) |
| [Renewal price guardrails](../skills/gtm-concession-policy/SKILL.md) | [Inputs](../skills/gtm-concession-policy/references/input.md) · [Schema](../skills/gtm-concession-policy/references/input.schema.json) | `python -I -B -S skills/gtm-concession-policy/scripts/run.py --demo` | [Result](../checks/gtm-concession-policy.json) · [Private](../skills/gtm-concession-policy/LICENSE) |
| [Renewal offer economics](../skills/gtm-renewal-uplift/SKILL.md) | [Inputs](../skills/gtm-renewal-uplift/references/input.md) · [Schema](../skills/gtm-renewal-uplift/references/input.schema.json) | `python -I -B -S skills/gtm-renewal-uplift/scripts/run.py --demo` | [Result](../checks/gtm-renewal-uplift.json) · [Private](../skills/gtm-renewal-uplift/LICENSE) |
| [Renewal forecast reconciliation](../skills/gtm-renewal-exposure/SKILL.md) | [Inputs](../skills/gtm-renewal-exposure/references/input.md) · [Schema](../skills/gtm-renewal-exposure/references/input.schema.json) | `python -I -B -S skills/gtm-renewal-exposure/scripts/run.py --demo` | [Result](../checks/gtm-renewal-exposure.json) · [Private](../skills/gtm-renewal-exposure/LICENSE) |
| [Retention portfolio stress test](../skills/gtm-retention-portfolio/SKILL.md) | [Inputs](../skills/gtm-retention-portfolio/references/input.md) · [Schema](../skills/gtm-retention-portfolio/references/input.schema.json) | `python -I -B -S skills/gtm-retention-portfolio/scripts/run.py --demo` | [Result](../checks/gtm-retention-portfolio.json) · [Private](../skills/gtm-retention-portfolio/LICENSE) |

[Back to the directory](#find-a-starting-point)

### Billing and fulfillment

Carry the booking into the invoice, payment and service registers. Check the weekly headline against open obligations and late corrections.

| Skill | Contract | Runnable example | Receipt and terms |
| --- | --- | --- | --- |
| [Signed order handoff](../skills/gtm-booking-handoff/SKILL.md) | [Inputs](../skills/gtm-booking-handoff/references/input.md) · [Schema](../skills/gtm-booking-handoff/references/input.schema.json) | `python -I -B -S skills/gtm-booking-handoff/scripts/run.py --demo` | [Result](../checks/gtm-booking-handoff.json) · [Private](../skills/gtm-booking-handoff/LICENSE) |
| [Billing schedule reconciliation](../skills/gtm-invoice-reconciliation/SKILL.md) | [Inputs](../skills/gtm-invoice-reconciliation/references/input.md) · [Schema](../skills/gtm-invoice-reconciliation/references/input.schema.json) | `python -I -B -S skills/gtm-invoice-reconciliation/scripts/run.py --demo` | [Result](../checks/gtm-invoice-reconciliation.json) · [Private](../skills/gtm-invoice-reconciliation/LICENSE) |
| [Receivables and unapplied cash](../skills/gtm-collections-aging/SKILL.md) | [Inputs](../skills/gtm-collections-aging/references/input.md) · [Schema](../skills/gtm-collections-aging/references/input.schema.json) | `python -I -B -S skills/gtm-collections-aging/scripts/run.py --demo` | [Result](../checks/gtm-collections-aging.json) · [Private](../skills/gtm-collections-aging/LICENSE) |
| [Recurring revenue waterfall](../skills/gtm-recurring-bridge/SKILL.md) | [Inputs](../skills/gtm-recurring-bridge/references/input.md) · [Schema](../skills/gtm-recurring-bridge/references/input.schema.json) | `python -I -B -S skills/gtm-recurring-bridge/scripts/run.py --demo` | [Result](../checks/gtm-recurring-bridge.json) · [Private](../skills/gtm-recurring-bridge/LICENSE) |
| [Commission statement review](../skills/gtm-compensation-check/SKILL.md) | [Inputs](../skills/gtm-compensation-check/references/input.md) · [Schema](../skills/gtm-compensation-check/references/input.schema.json) | `python -I -B -S skills/gtm-compensation-check/scripts/run.py --demo` | [Result](../checks/gtm-compensation-check.json) · [Private](../skills/gtm-compensation-check/LICENSE) |
| [Usage metering reconciliation](../skills/gtm-usage-metering/SKILL.md) | [Inputs](../skills/gtm-usage-metering/references/input.md) · [Schema](../skills/gtm-usage-metering/references/input.schema.json) | `python -I -B -S skills/gtm-usage-metering/scripts/run.py --demo` | [Result](../checks/gtm-usage-metering.json) · [Private](../skills/gtm-usage-metering/LICENSE) |
| [Contract ramp and proration](../skills/gtm-contract-ramp/SKILL.md) | [Inputs](../skills/gtm-contract-ramp/references/input.md) · [Schema](../skills/gtm-contract-ramp/references/input.schema.json) | `python -I -B -S skills/gtm-contract-ramp/scripts/run.py --demo` | [Result](../checks/gtm-contract-ramp.json) · [Private](../skills/gtm-contract-ramp/LICENSE) |
| [Service credit review](../skills/gtm-service-credits/SKILL.md) | [Inputs](../skills/gtm-service-credits/references/input.md) · [Schema](../skills/gtm-service-credits/references/input.schema.json) | `python -I -B -S skills/gtm-service-credits/scripts/run.py --demo` | [Result](../checks/gtm-service-credits.json) · [Private](../skills/gtm-service-credits/LICENSE) |
| [Payment recovery queue](../skills/gtm-payment-recovery/SKILL.md) | [Inputs](../skills/gtm-payment-recovery/references/input.md) · [Schema](../skills/gtm-payment-recovery/references/input.schema.json) | `python -I -B -S skills/gtm-payment-recovery/scripts/run.py --demo` | [Result](../checks/gtm-payment-recovery.json) · [Private](../skills/gtm-payment-recovery/LICENSE) |
| [Acquisition payback cohorts](../skills/gtm-cohort-payback/SKILL.md) | [Inputs](../skills/gtm-cohort-payback/references/input.md) · [Schema](../skills/gtm-cohort-payback/references/input.schema.json) | `python -I -B -S skills/gtm-cohort-payback/scripts/run.py --demo` | [Result](../checks/gtm-cohort-payback.json) · [Private](../skills/gtm-cohort-payback/LICENSE) |
| [Shipments and service obligations](../skills/gtm-shipment-grain/SKILL.md) | [Inputs](../skills/gtm-shipment-grain/references/input.md) · [Schema](../skills/gtm-shipment-grain/references/input.schema.json) | `python -I -B -S skills/gtm-shipment-grain/scripts/run.py --demo` | [Result](../checks/gtm-shipment-grain.json) · [Private](../skills/gtm-shipment-grain/LICENSE) |
| [Receipt and reversal reconciliation](../skills/gtm-settlement-links/SKILL.md) | [Inputs](../skills/gtm-settlement-links/references/input.md) · [Schema](../skills/gtm-settlement-links/references/input.schema.json) | `python -I -B -S skills/gtm-settlement-links/scripts/run.py --demo` | [Result](../checks/gtm-settlement-links.json) · [Private](../skills/gtm-settlement-links/LICENSE) |
| [Weekly queue definition bridge](../skills/gtm-queue-bridge/SKILL.md) | [Inputs](../skills/gtm-queue-bridge/references/input.md) · [Schema](../skills/gtm-queue-bridge/references/input.schema.json) | `python -I -B -S skills/gtm-queue-bridge/scripts/run.py --demo` | [Result](../checks/gtm-queue-bridge.json) · [Private](../skills/gtm-queue-bridge/LICENSE) |
| [Operating feed closure](../skills/gtm-feed-closure/SKILL.md) | [Inputs](../skills/gtm-feed-closure/references/input.md) · [Schema](../skills/gtm-feed-closure/references/input.schema.json) | `python -I -B -S skills/gtm-feed-closure/scripts/run.py --demo` | [Result](../checks/gtm-feed-closure.json) · [Private](../skills/gtm-feed-closure/LICENSE) |

[Back to the directory](#find-a-starting-point)

### Warehouse and operations

Set the grain and definition first. Check partitions and late arrivals before allocating a backfill or estimating savings from automation.

| Skill | Contract | Runnable example | Receipt and terms |
| --- | --- | --- | --- |
| [Metric definition bridge](../skills/gtm-metric-contract/SKILL.md) | [Inputs](../skills/gtm-metric-contract/references/input.md) · [Schema](../skills/gtm-metric-contract/references/input.schema.json) | `python -I -B -S skills/gtm-metric-contract/scripts/run.py --demo` | [Result](../checks/gtm-metric-contract.json) · [Private](../skills/gtm-metric-contract/LICENSE) |
| [Warehouse grain audit](../skills/gtm-warehouse-grain/SKILL.md) | [Inputs](../skills/gtm-warehouse-grain/references/input.md) · [Schema](../skills/gtm-warehouse-grain/references/input.schema.json) | `python -I -B -S skills/gtm-warehouse-grain/scripts/run.py --demo` | [Result](../checks/gtm-warehouse-grain.json) · [Private](../skills/gtm-warehouse-grain/LICENSE) |
| [Cost of a complete review](../skills/gtm-effort-budget/SKILL.md) | [Inputs](../skills/gtm-effort-budget/references/input.md) · [Schema](../skills/gtm-effort-budget/references/input.schema.json) | `python -I -B -S skills/gtm-effort-budget/scripts/run.py --demo` | [Result](../checks/gtm-effort-budget.json) · [Private](../skills/gtm-effort-budget/LICENSE) |
| [Shift coverage simulator](../skills/gtm-staffing-queue/SKILL.md) | [Inputs](../skills/gtm-staffing-queue/references/input.md) · [Schema](../skills/gtm-staffing-queue/references/input.schema.json) | `python -I -B -S skills/gtm-staffing-queue/scripts/run.py --demo` | [Result](../checks/gtm-staffing-queue.json) · [Private](../skills/gtm-staffing-queue/LICENSE) |
| [Rework by root cause](../skills/gtm-rework-drivers/SKILL.md) | [Inputs](../skills/gtm-rework-drivers/references/input.md) · [Schema](../skills/gtm-rework-drivers/references/input.schema.json) | `python -I -B -S skills/gtm-rework-drivers/scripts/run.py --demo` | [Result](../checks/gtm-rework-drivers.json) · [Private](../skills/gtm-rework-drivers/LICENSE) |
| [Automation break-even](../skills/gtm-automation-payback/SKILL.md) | [Inputs](../skills/gtm-automation-payback/references/input.md) · [Schema](../skills/gtm-automation-payback/references/input.schema.json) | `python -I -B -S skills/gtm-automation-payback/scripts/run.py --demo` | [Result](../checks/gtm-automation-payback.json) · [Private](../skills/gtm-automation-payback/LICENSE) |
| [Downstream schema impact](../skills/gtm-schema-impact/SKILL.md) | [Inputs](../skills/gtm-schema-impact/references/input.md) · [Schema](../skills/gtm-schema-impact/references/input.schema.json) | `python -I -B -S skills/gtm-schema-impact/scripts/run.py --demo` | [Result](../checks/gtm-schema-impact.json) · [Private](../skills/gtm-schema-impact/LICENSE) |
| [Revenue partition health](../skills/gtm-partition-health/SKILL.md) | [Inputs](../skills/gtm-partition-health/references/input.md) · [Schema](../skills/gtm-partition-health/references/input.schema.json) | `python -I -B -S skills/gtm-partition-health/scripts/run.py --demo` | [Result](../checks/gtm-partition-health.json) · [Private](../skills/gtm-partition-health/LICENSE) |
| [Late revenue restatement](../skills/gtm-late-arrivals/SKILL.md) | [Inputs](../skills/gtm-late-arrivals/references/input.md) · [Schema](../skills/gtm-late-arrivals/references/input.schema.json) | `python -I -B -S skills/gtm-late-arrivals/scripts/run.py --demo` | [Result](../checks/gtm-late-arrivals.json) · [Private](../skills/gtm-late-arrivals/LICENSE) |
| [Backfill window planner](../skills/gtm-backfill-budget/SKILL.md) | [Inputs](../skills/gtm-backfill-budget/references/input.md) · [Schema](../skills/gtm-backfill-budget/references/input.schema.json) | `python -I -B -S skills/gtm-backfill-budget/scripts/run.py --demo` | [Result](../checks/gtm-backfill-budget.json) · [Private](../skills/gtm-backfill-budget/LICENSE) |

[Back to the directory](#find-a-starting-point)

### Claims and reference rights

Check feature availability, wording, cited editions, reader access and reference permissions before reusing a claim.

| Skill | Contract | Runnable example | Receipt and terms |
| --- | --- | --- | --- |
| [Feature rollout eligibility](../skills/gtm-feature-scope/SKILL.md) | [Inputs](../skills/gtm-feature-scope/references/input.md) · [Schema](../skills/gtm-feature-scope/references/input.schema.json) | `python -I -B -S skills/gtm-feature-scope/scripts/run.py --demo` | [Result](../checks/gtm-feature-scope.json) · [Private](../skills/gtm-feature-scope/LICENSE) |
| [Claim arithmetic and denominators](../skills/gtm-claim-math/SKILL.md) | [Inputs](../skills/gtm-claim-math/references/input.md) · [Schema](../skills/gtm-claim-math/references/input.schema.json) | `python -I -B -S skills/gtm-claim-math/scripts/run.py --demo` | [Result](../checks/gtm-claim-math.json) · [Private](../skills/gtm-claim-math/LICENSE) |
| [Localized claim parity](../skills/gtm-localization-parity/SKILL.md) | [Inputs](../skills/gtm-localization-parity/references/input.md) · [Schema](../skills/gtm-localization-parity/references/input.schema.json) | `python -I -B -S skills/gtm-localization-parity/scripts/run.py --demo` | [Result](../checks/gtm-localization-parity.json) · [Private](../skills/gtm-localization-parity/LICENSE) |
| [Derivative content impact](../skills/gtm-content-lineage/SKILL.md) | [Inputs](../skills/gtm-content-lineage/references/input.md) · [Schema](../skills/gtm-content-lineage/references/input.schema.json) | `python -I -B -S skills/gtm-content-lineage/scripts/run.py --demo` | [Result](../checks/gtm-content-lineage.json) · [Private](../skills/gtm-content-lineage/LICENSE) |
| [Current playbook edition](../skills/gtm-edition-selection/SKILL.md) | [Inputs](../skills/gtm-edition-selection/references/input.md) · [Schema](../skills/gtm-edition-selection/references/input.schema.json) | `python -I -B -S skills/gtm-edition-selection/scripts/run.py --demo` | [Result](../checks/gtm-edition-selection.json) · [Private](../skills/gtm-edition-selection/LICENSE) |
| [Exact quotation anchor](../skills/gtm-quote-anchor/SKILL.md) | [Inputs](../skills/gtm-quote-anchor/references/input.md) · [Schema](../skills/gtm-quote-anchor/references/input.schema.json) | `python -I -B -S skills/gtm-quote-anchor/scripts/run.py --demo` | [Result](../checks/gtm-quote-anchor.json) · [Private](../skills/gtm-quote-anchor/LICENSE) |
| [Reader and purpose check](../skills/gtm-reader-access/SKILL.md) | [Inputs](../skills/gtm-reader-access/references/input.md) · [Schema](../skills/gtm-reader-access/references/input.schema.json) | `python -I -B -S skills/gtm-reader-access/scripts/run.py --demo` | [Result](../checks/gtm-reader-access.json) · [Private](../skills/gtm-reader-access/LICENSE) |
| [Answer reuse and invalidation](../skills/gtm-answer-reuse/SKILL.md) | [Inputs](../skills/gtm-answer-reuse/references/input.md) · [Schema](../skills/gtm-answer-reuse/references/input.schema.json) | `python -I -B -S skills/gtm-answer-reuse/scripts/run.py --demo` | [Result](../checks/gtm-answer-reuse.json) · [Private](../skills/gtm-answer-reuse/LICENSE) |
| [Customer proof permissions](../skills/gtm-reference-rights/SKILL.md) | [Inputs](../skills/gtm-reference-rights/references/input.md) · [Schema](../skills/gtm-reference-rights/references/input.schema.json) | `python -I -B -S skills/gtm-reference-rights/scripts/run.py --demo` | [Result](../checks/gtm-reference-rights.json) · [Private](../skills/gtm-reference-rights/LICENSE) |
| [Customer outcome comparability](../skills/gtm-outcome-basis/SKILL.md) | [Inputs](../skills/gtm-outcome-basis/references/input.md) · [Schema](../skills/gtm-outcome-basis/references/input.schema.json) | `python -I -B -S skills/gtm-outcome-basis/scripts/run.py --demo` | [Result](../checks/gtm-outcome-basis.json) · [Private](../skills/gtm-outcome-basis/LICENSE) |
| [Buyer and reference matching](../skills/gtm-reference-fit/SKILL.md) | [Inputs](../skills/gtm-reference-fit/references/input.md) · [Schema](../skills/gtm-reference-fit/references/input.schema.json) | `python -I -B -S skills/gtm-reference-fit/scripts/run.py --demo` | [Result](../checks/gtm-reference-fit.json) · [Private](../skills/gtm-reference-fit/LICENSE) |
| [Advocate contact capacity](../skills/gtm-advocate-load/SKILL.md) | [Inputs](../skills/gtm-advocate-load/references/input.md) · [Schema](../skills/gtm-advocate-load/references/input.schema.json) | `python -I -B -S skills/gtm-advocate-load/scripts/run.py --demo` | [Result](../checks/gtm-advocate-load.json) · [Private](../skills/gtm-advocate-load/LICENSE) |

[Back to the directory](#find-a-starting-point)

## Specialized reviews

[Second-use reviews](second.md) add a separate review command to the original 11 folders. They also include `scripts/handoff.py` with aggregate-only operator summaries. The original demo receipts stay unchanged.

| Skill | Contract | Runnable example | Receipt and terms |
| --- | --- | --- | --- |
| [Pipeline bridge](../skills/gtm-pipeline-bridge/SKILL.md) | [Inputs](../skills/gtm-pipeline-bridge/references/input.md) | `python -I -B -S skills/gtm-pipeline-bridge/scripts/run.py --demo` | [Result](../checks/gtm-pipeline-bridge.json) · [Private](../skills/gtm-pipeline-bridge/LICENSE) |
| [Declined work review](../skills/gtm-reopen-review/SKILL.md) | [Inputs](../skills/gtm-reopen-review/references/input.md) | `python -I -B -S skills/gtm-reopen-review/scripts/run.py --demo` | [Result](../checks/gtm-reopen-review.json) · [Private](../skills/gtm-reopen-review/LICENSE) |
| [Forecast audit](../skills/gtm-forecast-audit/SKILL.md) | [Inputs](../skills/gtm-forecast-audit/references/input.md) | `python -I -B -S skills/gtm-forecast-audit/scripts/run.py --demo` | [Result](../checks/gtm-forecast-audit.json) · [Private](../skills/gtm-forecast-audit/LICENSE) |
| [Buying group coverage](../skills/gtm-buying-group/SKILL.md) | [Inputs](../skills/gtm-buying-group/references/input.md) | `python -I -B -S skills/gtm-buying-group/scripts/run.py --demo` | [Result](../checks/gtm-buying-group.json) · [Private](../skills/gtm-buying-group/LICENSE) |
| [Renewal triage](../skills/gtm-renewal-triage/SKILL.md) | [Inputs](../skills/gtm-renewal-triage/references/input.md) | `python -I -B -S skills/gtm-renewal-triage/scripts/run.py --demo` | [Result](../checks/gtm-renewal-triage.json) · [Private](../skills/gtm-renewal-triage/LICENSE) |
| [Territory routing audit](../skills/gtm-route-audit/SKILL.md) | [Inputs](../skills/gtm-route-audit/references/input.md) | `python -I -B -S skills/gtm-route-audit/scripts/run.py --demo` | [Result](../checks/gtm-route-audit.json) · [Private](../skills/gtm-route-audit/LICENSE) |
| [Motive brief](../skills/gtm-motive-brief/SKILL.md) | [Inputs](../skills/gtm-motive-brief/references/input.md) | `python -I -B -S skills/gtm-motive-brief/scripts/run.py --demo` | [Result](../checks/gtm-motive-brief.json) · [Private](../skills/gtm-motive-brief/LICENSE) |
| [Minimum useful question](../skills/gtm-question-plan/SKILL.md) | [Inputs](../skills/gtm-question-plan/references/input.md) | `node skills/gtm-question-plan/scripts/run.mjs --demo` | [Result](../checks/gtm-question-plan.json) · [Private](../skills/gtm-question-plan/LICENSE) |
| [Policy experiment review](../skills/gtm-policy-review/SKILL.md) | [Inputs](../skills/gtm-policy-review/references/input.md) | `node skills/gtm-policy-review/scripts/run.mjs --demo` | [Result](../checks/gtm-policy-review.json) · [Private](../skills/gtm-policy-review/LICENSE) |
| [Commercial claim review](../skills/gtm-claim-review/SKILL.md) | [Inputs](../skills/gtm-claim-review/references/input.md) | `python -I -B -S skills/gtm-claim-review/scripts/run.py --demo` | [Result](../checks/gtm-claim-review.json) · [Private](../skills/gtm-claim-review/LICENSE) |
| [Pilot pairing](../skills/gtm-pilot-pairs/SKILL.md) | [Inputs](../skills/gtm-pilot-pairs/references/input.md) | `python -I -B -S skills/gtm-pilot-pairs/scripts/run.py --demo` | [Result](../checks/gtm-pilot-pairs.json) · [Private](../skills/gtm-pilot-pairs/LICENSE) |

## Operating limits

Every runner reads supplied local files, computes a bounded result and prints a report. It has no send, purchase, account edit or CRM write permission. The original fixtures use pseudonymous examples. Each root and component license still requires its own distribution decision. No unit has been cleared for public use.

Inspect [the local component inventory](../checks/materials.json) or run `python -I -B -S gtm.py check` from the root. The [five reply procedures](reply-guides.md) use human judgment. They are separate from these executable reviews.

## Where calculations live

Edit each decision in the owning skill's `scripts/run.py` or its named specialist engine. Shared CSV and file entry points live in `tools/agent_csv.py` and `tools/agent_files.py`. Shared CSV validation lives in `tools/revenue_runtime.py`. Lifecycle decisions live in `workflows/lifecycle.py`. Queue time lives in `workflows/staffed.py`. The corresponding standalone copies travel with installed skills.

After reviewing a change, regenerate those copies with `python -I -B -S tools/sync_units.py --write`. Run the command again without `--write` to check parity, then `python -I -B -S gtm.py check` to verify the full inventory. Do not fix a mismatch by blindly accepting new hashes. Team membership comes from the playbooks and [team definitions](../workflows/teams.json). [Role definitions](../workflows/roles.json) select a smaller set without maintaining a separate calculation.
