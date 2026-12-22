# Run a revenue check from local files

Use Python 3.11 or later from this repository root. All examples are fictional. Work in a private directory outside this checkout. Substitute an existing absolute path for `PRIVATE`. The operator and the independent roster owner have different jobs.

## Run the first case

```sh
python -I -B -S workflows/operate.py data-quality --demo --memo
python -I -B -S workflows/operate.py data-quality --demo --repaired --prior skills/gtm-data-quality/examples/input.json --memo --out PRIVATE/second.json
```

The first run exits 3 with two records under review and USD 470.00 at risk. They belong to one identity group. The second run compares a corrected book to the old inputs. Check which flags cleared, which IDs disappeared, and which amounts moved. The old report remains untouched. Investigate missing IDs separately.

## Replace the examples

```sh
python -I -B -S workflows/exports.py --skill gtm-data-quality --templates PRIVATE/exports
python -I -B -S workflows/steward.py data-quality --scope workflows/examples/steward/scope.json --members workflows/examples/steward/members.csv --out PRIVATE/independent.json
python -I -B -S workflows/operate.py data-quality --tables PRIVATE/exports --register PRIVATE/independent.json --out PRIVATE/review.json --memo
python -I -B -S workflows/gate.py PRIVATE/review.json
```

1. An operator edits `columns.json` to match actual headings, scope, cut, currency and thresholds. Replace all fictional CSVs. Use the [schema index](../docs/materials.md) to check field names, nulls and units. With an already normalized, controlled JSON packet, use `--input FILE`.
2. A steward prepares a [scope](examples/steward/scope.json) and [membership list](examples/steward/members.csv) independently. Each row names a table and expected ID. Distinct source names alone do not prove independence. Check page boundaries and counts against an authoritative report. A register built by reading the same export cannot reveal a missing page.
3. Keep the full packet private. `--memo` shortens the display but can still print record IDs, owner totals and scope. `--out` creates a new file with the full evidence even alongside `--memo`. Protect the file and the terminal log. See [output handling](../SECURITY.md#what-the-output-can-reveal). Use a new name after a correction. To save normalized input for `--prior`, run `workflows/exports.py --skill gtm-data-quality --read PRIVATE/exports --register PRIVATE/independent.json --emit-input` using Python and capture UTF-8 JSON. Do not feed a result back as input.
4. Preserve the old packet and register. Rerun with the new cut under the same scope and currency. Read `comparison.absent_from_new_review` before treating a smaller list of problems as an improvement.

## Eight starting points

Each row is a suffix for `python -I -B -S workflows/operate.py NAME --demo --memo`. Drop `--memo` for row-level evidence. Use `--repaired` for an independent second fixture. The same interface runs all 105 typed checks. The [pipeline bridge](../skills/gtm-pipeline-bridge/references/weekly.md) has a separate two-cut interface.

| Check | First decision | Evidence to inspect |
| --- | --- | --- |
| [data-quality](../skills/gtm-data-quality/SKILL.md) | Which identity group should a steward review once? | `work.groups` and `exposure_by_owner_minor` count each source row once. Only merge identities after source review. |
| [crm-migration](../skills/gtm-crm-migration/SKILL.md) | Which changes are safe to stage for review? | `work.proposed` contains expected and proposed target rows. Compare a fresh cut to the old packet. A concurrent edit removes that change and appears in `old_plan_readback`. |
| [routing-simulation](../skills/gtm-routing-simulation/SKILL.md) | Who misses a start when a rep is absent? | Compare the current roster with `--absent R4`. Review displaced, newly covered and reassigned leads by area. Exposure can change even at equal placement counts. |
| [campaign-attribution](../skills/gtm-campaign-attribution/SKILL.md) | How much is still unassigned? | Follow `work.opportunities[].why` to ineligible, late, old and repeated touches. The first case allocates USD 100.01 and leaves USD 40.00 unattributed. |
| [conversion-revisions](../skills/gtm-conversion-revisions/SKILL.md) | Which event changed a published order? | Check the event ID, effective and known minutes in `changes_after_freeze`. A broken sequence withholds the net. Keep the old publication. |
| [forecast-backtest](../skills/gtm-forecast-backtest/SKILL.md) | Which series has enough mature observations? | Compare baseline and model errors on paired windows by series. Separate late evidence, missing outcomes and immature windows. Respect `minimum_met` for each series. |
| [warehouse-grain](../skills/gtm-warehouse-grain/SKILL.md) | Can the dashboard refresh? | Run the [read-only fact query](../warehouse/fact_review.sql) with `:as_of` bound to the same cut. Look for a fanout and an unmatched fact even if their amounts cancel. |
| [event-delivery](../skills/gtm-event-delivery/SKILL.md) | What offset can the consumer acknowledge? | Checkpoint 43 survives a lost reply at 44. Keep later effects behind the gap. Ask the named owner to read back the original key. No retry is authorized. |

## Rehearse a service day across time zones

```sh
python -I -B -S workflows/operate.py routing-simulation --input workflows/examples/territory-local.json --memo
python -I -B -S workflows/operate.py routing-simulation --input workflows/examples/territory-local.json --absent R4 --memo
```

[The timestamped packet](examples/territory-local.json) uses `gtm-routing-local/1`. Give one service midnight and planning instant with explicit UTC offsets. Each rep's opening and closing times and each lead's arrival and latest start carry their own offset. The adapter converts them to elapsed minutes from that midnight. Supply the correct offset at each instant. The tool cannot infer daylight-saving transitions. Split a window beyond the 1,440-minute horizon. Keep absent reps in the roster. Existing reservations occupy the earliest slots. A named account still requires its permitted owner.

For several controlled service dates, add one `--prior PATH` per earlier input, up to 52. The same absence scenario applies to each day. Keep unique dates. Check `comparison.matched_capacity` before comparing missed starts and displacement. Equal slots alone cannot establish equal selling difficulty, effort or revenue.

## Machine handoff

| Exit | Meaning | Next step |
| --- | --- | --- |
| 0 REVIEW | Computed for human review | Recheck source authority before use. |
| 2 INVALID | Shape, units or destination conflict | Repair the named field or choose a fresh destination. |
| 3 HOLD | A completed check has exceptions | Keep the owner and original due date. |
| 4 UNVERIFIED | A population or evidence control failed | Recover the independent source before quoting amounts. |
| 5 UNAVAILABLE | Input or storage cannot be read | Restore authorized local access. |

`workflows/gate.py` reads one supported JSON report from a path or stdin. It maps a comparison, operating check, weekly cut, linked review, branch queue or delivery readback to `process-result/1`. It cannot authenticate receipts. It always sets `authorized` false. Unknown shapes fail closed. Use `workflows/desk.py intake --demo --strict` for the same exit convention on a linked desk. A legacy demonstration can exit 0 after showing a valid hold. Check its JSON state before continuing.
