# Is this queued preview still reviewable?

For a policy owner checking one queued local draft. This check cannot issue permission or start a task.

```sh
node scripts/review.mjs --demo
node scripts/review.mjs examples/hold.json
```

Use the [local example](../examples/review.json) for the exact `queued-review/1` fields. Replace the file argument with a permitted local copy. The caller supplies current rights. Run only on inputs already permitted for this audience. Keep the JSON report private. A review is advice, never execution authority.

Supply a trusted current tick, positive maximum age, active preview window, current and queued scope, policy and revision. Evidence is a single authoritative series with distinct ticks. The latest known item wins. A withdrawal or unknown cannot restore an earlier positive.

## Independent check

At tick 14 the source at 12 is recent. At 15 the permit has expired even though the source remains acceptable. Change the source at 13 to withdrawn. No acceptable evidence remains.

Compare the [hold input](../examples/hold.json) and [expected results](../examples/review.expected.json) with the `result` object. A malformed contract stops with exit 2.

The owner can require another review earlier. A current host must still compare exact payload, revocation and consent inside its start transaction.

## Version and terms

Review v1 adds the second local entry point. The [original input](input.md) and runner remain separate. The [unit terms](../LICENSE) and parent distribution review still apply. This unit is held for private evaluation.
