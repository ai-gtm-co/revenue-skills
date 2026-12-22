---
name: gtm-event-delivery
description: "Review an ordered outbox, retry evidence and idempotency keys after an integration interruption. Identify the first blocked offset, missing acknowledgements, conflicting payloads and safe recovery actions."
---

# Event delivery recovery

Find the first unconfirmed offset. Cite the original business key, provider evidence, retry owner and earliest check. Keep the checkpoint behind every gap. A clock alone cannot settle an unknown effect.

With the full repository, run `python -I -B -S workflows/operate.py event-delivery --demo --memo` at its root. Keep the complete local JSON with `--out` at a fresh private path. The standalone workflow below uses just this unit.

Freeze one stream and its checkpoint. Tie each stable idempotency key to one immutable body reference, entity, operation and revision. Use a complete list of pending offsets and an independent destination receipt log. Treat missing evidence as uncertainty.

Read the first barrier. LOOKUP requires a read by the same key. Only positive observation or verified absence resolves a timeout. Respect the provider wait and local backoff. Escalate conflicts, gaps, rejected requests and exhausted retries. Never advance a checkpoint around an unresolved item.

Explain the next action and the required evidence to the integration owner. Rehearse with a corrected receipt log. This tool has no connector and cannot issue, retry or delete anything.

## Run locally

Read the [input contract](references/input.md) and keep the original extracts read-only. From this folder with Python 3.11 or later, compare the example, the corrected case and a missing row.

```sh
python -I -B -S scripts/run.py --demo
python -I -B -S scripts/run.py examples/repaired.json
python -I -B -S scripts/run.py examples/hold.json --aggregate
```

Use `python -I -B -S scripts/run.py path/to/input.json` for an approved local file. Use `--aggregate` to omit row details. An unverified population blocks all conclusions. REVIEW still requires human review. No external actions are available.

## Did the timed-out request actually commit before the reply disappeared?

Request an observation under the same delivery key. Match the payload and revision before another attempt. A retry is unsafe while an earlier effect is unresolved.

Run `python -I -B -S scripts/compare.py --demo` from this folder for a worked comparison. For a local comparison, pass `--before` and `--after` with two input JSON files, one after each option. The [decision card](references/decision.json) names the measures to inspect.

Compare shared record IDs first. An addition or removal holds the comparison for an explanation. A cleared issue means the same ID no longer triggered a rule. Check dates and policy changes before interpreting it. A related review is `gtm-sync-replay`.
