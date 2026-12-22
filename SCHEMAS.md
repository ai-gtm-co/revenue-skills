# Input contracts for the nine starters

The bridge accepts dated files. The other eight checks accept a typed JSON record or a mapped group of CSVs and an independently maintained roster. Run commands from the repository root.

| Workflow | Fields and rules | Worked inputs |
| --- | --- | --- |
| [Pipeline bridge](skills/gtm-pipeline-bridge/SKILL.md) | [Mapping and controls](skills/gtm-pipeline-bridge/references/weekly.md) | [Two exports](skills/gtm-pipeline-bridge/examples/weekly) |
| [CRM data quality](skills/gtm-data-quality/SKILL.md) | [Guide](skills/gtm-data-quality/references/input.md) · [Schema](skills/gtm-data-quality/references/input.schema.json) | [Original](skills/gtm-data-quality/examples/input.json) · [Repaired](skills/gtm-data-quality/examples/repaired.json) |
| [CRM migration planner](skills/gtm-crm-migration/SKILL.md) | [Guide](skills/gtm-crm-migration/references/input.md) · [Schema](skills/gtm-crm-migration/references/input.schema.json) | [Original](skills/gtm-crm-migration/examples/input.json) · [Repaired](skills/gtm-crm-migration/examples/repaired.json) |
| [Routing and territory simulator](skills/gtm-routing-simulation/SKILL.md) | [Guide](skills/gtm-routing-simulation/references/input.md) · [Schema](skills/gtm-routing-simulation/references/input.schema.json) | [Original](skills/gtm-routing-simulation/examples/input.json) · [Repaired](skills/gtm-routing-simulation/examples/repaired.json) |
| [Campaign credit reconciliation](skills/gtm-campaign-attribution/SKILL.md) | [Guide](skills/gtm-campaign-attribution/references/input.md) · [Schema](skills/gtm-campaign-attribution/references/input.schema.json) | [Original](skills/gtm-campaign-attribution/examples/input.json) · [Repaired](skills/gtm-campaign-attribution/examples/repaired.json) |
| [Conversion revision ledger](skills/gtm-conversion-revisions/SKILL.md) | [Guide](skills/gtm-conversion-revisions/references/input.md) · [Schema](skills/gtm-conversion-revisions/references/input.schema.json) | [Original](skills/gtm-conversion-revisions/examples/input.json) · [Repaired](skills/gtm-conversion-revisions/examples/repaired.json) |
| [Rolling forecast backtest](skills/gtm-forecast-backtest/SKILL.md) | [Guide](skills/gtm-forecast-backtest/references/input.md) · [Schema](skills/gtm-forecast-backtest/references/input.schema.json) | [Original](skills/gtm-forecast-backtest/examples/input.json) · [Repaired](skills/gtm-forecast-backtest/examples/repaired.json) |
| [Warehouse grain audit](skills/gtm-warehouse-grain/SKILL.md) | [Guide](skills/gtm-warehouse-grain/references/input.md) · [Schema](skills/gtm-warehouse-grain/references/input.schema.json) | [Original](skills/gtm-warehouse-grain/examples/input.json) · [Repaired](skills/gtm-warehouse-grain/examples/repaired.json) |
| [Event delivery recovery](skills/gtm-event-delivery/SKILL.md) | [Guide](skills/gtm-event-delivery/references/input.md) · [Schema](skills/gtm-event-delivery/references/input.schema.json) | [Original](skills/gtm-event-delivery/examples/input.json) · [Repaired](skills/gtm-event-delivery/examples/repaired.json) |

## Use the separate account register

Follow [the import steps](workflows/operate.md#replace-the-examples). The fictional CSV templates contain a sample register for practicing the file layout. The exercise uses a different register built from [steward membership](workflows/examples/steward/members.csv). Real controls must come from a separate authority.

A result of HOLD can be a correct decision. UNVERIFIED means the population check failed. In that state, repair the evidence before quoting any amount. A change from HOLD to REVIEW does not authorize an external action. Keep the original cut alongside the new one.

## Try another operator question

~~~sh
python -I -B -S workflows/operate.py routing-simulation --input workflows/examples/territory-local.json --absent R4 --memo
python -I -B -S workflows/operate.py warehouse-grain --demo --memo
python -I -B -S workflows/operate.py event-delivery --demo --repaired --memo
~~~

The first two examples deliberately hold. Check who misses a start and which fact a join duplicates. The last advances the example checkpoint to 48 after the earlier gap clears. The operator must confirm the upstream receipt independently.
