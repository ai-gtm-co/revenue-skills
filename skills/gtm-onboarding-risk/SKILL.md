---
name: gtm-onboarding-risk
description: "Audit customer implementation milestones for blocked prerequisites, missing owners, cycles and out-of-order completion before a launch review."
---

# Implementation dependency review

Which prerequisite actually blocks the next customer milestone?

Use one stable milestone ID per implementation. Record prerequisites as directed links from required work to dependent work. Check cross-account edges and cycles before computing readiness. Preserve the first uncompleted prerequisite even if a dependent owner marks work complete.

## Run the review

Use [the input guide](references/input.md) to map an approved local export. The [JSON Schema](references/input.schema.json) describes the fields. From this skill directory run the following with Python 3.11 or newer.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py /path/to/input.json --aggregate
```

## Return the decision

Show the earliest open root, its owner, blocked work and overdue count. A completed milestone with an unfinished predecessor needs evidence repair. Never propose a launch based only on a green project summary.

Verify the first open dependency with its owner and rerun the downstream readiness check. The owner is implementation operations. With UNVERIFIED, withhold the entire result. With CHECKED, separate the flagged records from the reviewable ones. Show individual records only to a reviewer who needs them. This review performs no external actions.

## Which single prerequisite would release the most downstream work?

Check the unresolved parent milestone and ask the owner for dated completion evidence. Recompute descendants. Do not count each blocked descendant as a separate root problem.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-product-activation`.
