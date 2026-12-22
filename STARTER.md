# Start with nine workflows

[All 121 skills](CATALOG.md) · [Back to overview](README.md)

Extract the whole ZIP or clone the repository. From its root, run the example with Python 3.12. No packages, keys or account needed.

~~~sh
python -I -B -S try_case.py
~~~

The [exercise](try_case.py) checks the expected decision, a failure and its repair. Exit 0 means the checks passed. Add `--json` for the underlying figures.

## How much is under review

<picture>
  <source media="(max-width: 640px)" srcset="docs/decision-small.svg">
  <img src="docs/decision.svg" width="940" alt="Two duplicate candidates carry $250 and $220 of exposure. Count their $470 total once. Fictional example.">
</picture>

*Fictional data.* [Open Review.html locally to compare three decisions](Review.html) · [Inspect the numbers](docs/result.json)

The first review finds $5,500 appearing and €75.19 disappearing from a pipeline. The second uses an independent account list. A missing row stops the review. Restoring the row exposes a $470 identity group. Correcting the records clears the flags while both IDs remain present.

## Choose a decision

| Workflow | What the first example reveals |
| --- | --- |
| [Pipeline bridge](skills/gtm-pipeline-bridge/SKILL.md) | A zero arithmetic residual leaves two unexplained membership changes. |
| [Data quality](skills/gtm-data-quality/SKILL.md) | Two flagged accounts form a single review group. |
| [CRM migration](skills/gtm-crm-migration/SKILL.md) | Four proposals can be reviewed, three are held and one record stays untouched. |
| [Territory simulation](skills/gtm-routing-simulation/SKILL.md) | The proposal gains two starts and displaces one. Try an absence before changing coverage. |
| [Campaign attribution](skills/gtm-campaign-attribution/SKILL.md) | $100.01 receives credit. Another $40 has no eligible touch. |
| [Conversion revisions](skills/gtm-conversion-revisions/SKILL.md) | A broken sequence withholds the net change to a published order. |
| [Forecast backtest](skills/gtm-forecast-backtest/SKILL.md) | Only two pairs have mature outcomes. Two must wait. |
| [Warehouse grain](skills/gtm-warehouse-grain/SKILL.md) | A join adds $600 and loses $500. A $100 aggregate gap understates the problem. |
| [Event delivery](skills/gtm-event-delivery/SKILL.md) | The last confirmed offset is 43. Read back 44 before advancing. |

## Change the decision

```sh
python -I -B -S workflows/operate.py data-quality --demo --memo
python -I -B -S workflows/operate.py data-quality --demo --repaired --prior skills/gtm-data-quality/examples/input.json --memo
```

The first command exits **3** because a business decision is on hold. The second exits **0** when the corrected fixture is ready for human review. Drop `--memo` to see the underlying records. The pipeline bridge has its [own two-export command](skills/gtm-pipeline-bridge/references/weekly.md).

Use the [input index](SCHEMAS.md) to pick a contract, then [generate CSV templates and a separate roster](workflows/operate.md). Never treat a roster calculated from the input as independent evidence. Each skill also includes a guide and an example inside its own directory. The SQL comparison uses Python’s local SQLite engine.
