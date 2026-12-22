# Which mandate is missing at this site?

For a site steward checking role coverage across sibling sites. The distinct-person matcher remains a separate check.

```sh
python -I -B -S scripts/review.py --demo
python -I -B -S scripts/review.py examples/hold.json
```

Use the [local example](../examples/review.json) for the exact `site-roles/1` fields. Replace the file argument with a permitted local copy. The caller supplies current rights. Run only on inputs already permitted for this audience. Keep the JSON report private. A review is advice, never execution authority.

Use one current declaration per site and role, evidence ID and inclusive start, exclusive end ticks. Supply required role IDs, the selected parent and site and whether a research question may be proposed. Never include a name.

## Independent check

At tick 15 the signoff mandate for E has expired. The same role at W cannot fill the gap. Set `questions` to false and even the internal question disappears.

Compare the [hold input](../examples/hold.json) and [expected results](../examples/review.expected.json) with the `result` object. A malformed contract stops with exit 2.

The steward can require an additional role. Only a current local record can fill it.

## Version and terms

Review v1 adds the second local entry point. The [original input](input.md) and runner remain separate. The [unit terms](../LICENSE) and parent distribution review still apply. This unit is held for private evaluation.
