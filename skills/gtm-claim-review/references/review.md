# Has the supporting page disappeared or changed its position?

For a researcher tracking one site claim before reusing a draft. This checks reviewed source records. It cannot interpret a page on its own.

```sh
python -I -B -S scripts/review.py --demo
python -I -B -S scripts/review.py examples/hold.json
```

Use the [local example](../examples/review.json) for the exact `claim-history/1` fields. Replace the file argument with a permitted local copy. The caller supplies current rights. Run only on inputs already permitted for this audience. Keep the JSON report private. A review is advice, never execution authority.

Use one ordered observation per integer tick. Supply support ID, site, source resource, revision and half-open offsets in the same source text. A missing page or timeout targets a prior ID with a null source. An explicit withdrawal names a later revision of the same resource. Drafts name their dependency.

## Independent check

Set `known` to 11. E1 remains the earlier citation at offsets [28,57), but F2 makes the draft unavailable. At 15, E2 explicitly withdraws it. Neither state permits reuse. A new support ID does not repair an older draft automatically.

Compare the [hold input](../examples/hold.json) and [expected results](../examples/review.expected.json) with the `result` object. A malformed contract stops with exit 2.

The researcher can require a stronger source or a shorter recheck interval. A disappearance alone cannot prove withdrawal.

## Version and terms

Review v1 adds the second local entry point. The [original input](input.md) and runner remain separate. The [unit terms](../LICENSE) and parent distribution review still apply. This unit is held for private evaluation.
