# Reusable workflow patterns

These recipes are local starting points for process design. No accounts, network calls, environment secrets or scheduled runs are required. Use [the full case](operations.md) when the same rows must travel between stages.

For four related checks with shared IDs and separate population controls, use the [review desk](reviews.md). It supports linked CSV sets, template corrections, one-record traces and SQL readback.

## Integrating time-sensitive decisions

[Four runnable examples](timing.md) · [Input contracts](../docs/materials.md) · [Review store](../warehouse/reviews.sql)

### Capture once, replay by receipt

Keep the producer, event ID, source timestamp and immutable first receipt on each logical conversion. Store delivery attempts separately. First group on the producer and event pair, then check the order and payload before collapsing callbacks. Route a changed value to an explicit revision. Preserve divergent deliveries for the operator. A delivery ID alone cannot identify a business event.

### Reconstruct a decision without hindsight

Require both the effective time and knowledge time to pass their respective cutoffs before ranking versions. Select one full version, then carry its ID to rates, stage and the published line. A corrected historical view may advance knowledge time only. Today's view may advance both times. Retain all three views. Require a known quote and check its age against observation time before translating the amount.

### Close a partition

Define one interval with its left boundary included and right boundary excluded. Compare its end with each required feed's exclusive coverage watermark and the review buffer. Verify the inspection time separately. A late refund or conversion belongs to its original reporting population and a new review edition. Use the signed change and count movement as separate columns. Keep each native currency on the balance row.

### Compare two policies

Preserve the evidence, population and applied controls. Vary one parameter, rebuild the eligible set, and solve the queue or reporting choice from scratch. Show displaced records and empty plans. Pair the baseline and candidate on an immutable ID before comparing them. Keep results local until the responsible operator reviews the proof.

## 1. Run a review from two CSV cuts

```sh
python -I -B -S workflows/exports.py --skill gtm-data-quality --templates initial
python -I -B -S workflows/exports.py --skill gtm-data-quality --templates revised --repaired
python -I -B -S workflows/exports.py --skill gtm-data-quality --read initial --register initial/register.json
python -I -B -S workflows/exports.py --skill gtm-data-quality --read revised --register revised/register.json --aggregate
```

Use any of the 105 schema-backed skills. Keep its contract, mapped headers and independent list of expected row IDs together for review. `--emit-input` prints the assembled input including its rows and control for an approved local consumer. Never send this output to a shared channel. To compare controlled JSON cuts, use the unit's `scripts/compare.py --before first.json --after second.json`. Changes in scope or currency withhold the comparison. New or removed result IDs require a population review. Where two legacy cases have different contracts the tool compares selected summaries only. Verify their basis independently.

## 2. Prepare an editable team agenda

```sh
python -I -B -S workflows/exports.py --play signals --templates account-review
python -I -B -S workflows/play.py signals --agenda account-review/review.json
python -I -B -S workflows/exports.py --play lifecycle --templates retention-review --repaired
python -I -B -S workflows/play.py lifecycle --agenda retention-review/review.json
```

Use any of the 29 [ordered playbooks](plays.json). The templates contain ordinary input files and a manifest of relative paths. Replace fictional content only with authorized local material. A blocked prerequisite leaves its dependent task waiting, while independent work remains visible. These are separate questions. A successful step never forwards its data or silently joins a different customer population.

## 3. Move from proposed image to observed effect

| Boundary | Stable key | Check before advancing | Recovery |
| --- | --- | --- | --- |
| Source to staging | Source ID plus target ID | Exact external identity, prior version, policy and owner | Quarantine the full collision group and retain the original snapshot. |
| Staging to outbox | Immutable logical key | Same entity, operation, target revision and body reference on every replay | Correct conflicts at the source. Never mint a new key to bypass an uncertain effect. |
| Outbox to receipt | Partition and offset | Consecutive confirmations and a retained receipt for the logical effect | After timeout, look up by key. Only verified absence permits another attempt under the retry budget. |
| Receipt to readback | Destination ID and proposed version | Compare every controlled field, including preference restrictions | Fetch another readback and hold the cutover on any disagreement. |
| Readback to reversal | Exact proposed after-image | Preflight all inverses before changing any row | Preserve all rows if any version differs. |
| Review to warehouse | Run identity and fact key | Stable grain, business date and knowledge date | Keep the original cut. Create a separate restatement for late evidence. |

For the supplied cutover rehearsal every delivery body is a full planned after-image. Its reference in `bodies.csv` is the lowercase SHA-256 of the UTF-8 JSON object with recursively sorted keys, ASCII escapes and compact separators, no final newline. The independent producer should bind that reference before handing off the batch. A body reference establishes content equality only. The integrated recipe handles one ordered upsert window. Use the standalone [event recovery skill](../skills/gtm-event-delivery/SKILL.md) to study tombstones, gaps and exhausted retries.

## 4. Keep optional marketing separate from outcomes

Use [journey simulation](../skills/gtm-lifecycle-journey/SKILL.md) to identify exits, cooling periods and permission holds. Use [holdout analysis](../skills/gtm-incrementality/SKILL.md) to compare the originally assigned groups. Use [campaign credit](campaigns.md) to follow the resulting money. A contact may be excluded from further messages and still belong in the original experiment denominator. Neither credit assignment nor a modeled signal grants contact permission.

## 5. Verify forecast evidence

Freeze predictions and their baselines at issuance. Evaluate [rolling backtests](../skills/gtm-forecast-backtest/SKILL.md) on a common observed horizon. Compare [stage scenarios](../skills/gtm-forecast-scenarios/SKILL.md) against [booking grain](../skills/gtm-warehouse-grain/SKILL.md). Escalate a missing outcome to the forecast owner and an unmatched booking to analytics engineering. Keep the two denominators separate.

## 6. Compare a constrained proposal

Run `python -I -B -S workflows/tradeoffs.py presales --demo --memo` to remove each open specialist slot in turn. Use `placements` to locate the next better affordable package mix, `concessions` for demand weights, one fewer review or one lost renewal, and `clarifications` to protect the fallback or withhold the assumed weights. The [four complete examples](allocation.md) use the same skill files as the independent checks. Keep the real controls separate from the edited folder.

For an internal analysis layer, persist a **new** database via `--warehouse` on the planning command. [Queries](../warehouse/scenario-recipes.sql) separate the movement of records from the movement of choices. A request switching from S1 to S2 changes one record and two selection memberships. Never multiply a portfolio measure by either count. Retain withheld values as null.
