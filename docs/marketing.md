# Route a marketing result to a reviewer

Use [creative clearance](../skills/gtm-creative-clearance/SKILL.md) to match proposed placements to the supplied register. Use [campaign attribution](../skills/gtm-campaign-attribution/references/attribution.md) to reconcile credit. Neither check authorizes a launch, spend or contact.

## Inspect a local decision

Run from the library root with Python 3.11 or later. These fictional packets both exit 3. The first page shows only a clear placement while the full set contains one hold.

~~~sh
python -I -B -S gtm.py agent creative-clearance --demo --records 1
python -I -B -S gtm.py agent creative-clearance --demo --exceptions 10
~~~

Pass the intended meeting date as `--review-date YYYY-MM-DD` when reviewing a later decision. The default is the packet cutoff. A register must remain valid through the meeting. No calculation verifies the register's origin, the completeness of the upstream export or current live assets.

| Exit | State | Reviewer action |
| --- | --- | --- |
| 0 | REVIEW | Inspect the checked evidence with the responsible operator. |
| 2 | INVALID | Correct input shape, mapping or supplement errors. |
| 3 | HOLD | Read all exceptions. Resolve each hold before reconsidering the packet. |
| 4 | UNVERIFIED | Obtain a complete, current, independent register and reconcile the full export. |

The agent emits `agent-review/1` with top-level `state` and `checked`. Detail emits `gtm.review/1` with `result.schema` set to `revenue-check/1`, `result.state` and `result.total`. Always check `population`, `held`, `reviewable` and issues on the same object. Counts apply to the full packet. For private pages, follow `next_offset` until it is null on the unchanged packet. See [uncovered intervals](../skills/gtm-creative-clearance/references/input.md) and [restricted ID diagnostics](../skills/gtm-campaign-attribution/references/attribution.md).

## Check both JSON and process status

The library's [review gate](../tools/review_gate.py) reads one command's stdout and returns REVIEW (0) or STOP (4). Supply the actual process exit code and the independently expected skill, cutoff and review date. Stop on missing output, an unexpected exit, stderr, timeout or any parsing failure. This PowerShell example uses a fictional repaired packet as a local file.

~~~powershell
$skill = 'gtm-creative-clearance'
$folder = "skills/$skill"
$output = python -I -B -S "$folder/scripts/run.py" "$folder/examples/repaired.json" --aggregate --review-date 2026-12-01
$code = $LASTEXITCODE
$output | python -I -B -S tools/review_gate.py --skill $skill --exit-code $code --as-of 2026-11-30 --review-date 2026-12-01
~~~

For Python integrations pass captured stdout to `ready(raw, skill=..., exit_code=..., as_of=..., review_date=...)`. Use only a trusted local process. The gate checks decision consistency. It cannot authenticate saved files or detect an example passed through the ordinary input option. Keep evidence private.

The gate accepts full or aggregate detail and unpaged agent JSON for these two skills. It rejects demos, pages, unknown schemas, contradictory counts and expired controls. It excludes model comparisons and change reports. Ordinary campaign checks use event dates and account matches only. For recording dates and explicit opportunity links use the history-aware comparison separately. Keep its opening and restated results distinct.

## Verify the installation

~~~sh
python -I -B -S checks/check_marketing.py
python -I -B -S tools/sync_units.py
python -I -B -S gtm.py check
~~~

The focused test copies each complete skill to temporary storage and exercises clean and held packets, malformed JSON decisions, missing populations, private diagnostics, date boundaries, pagination and history.
