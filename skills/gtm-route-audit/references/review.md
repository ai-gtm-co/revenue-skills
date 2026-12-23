# Which assignment has a current review?

For territory operations reconciling one site and one proposed value. Use the ordinary routing optimizer separately for team capacity.

```sh
python -I -B -S scripts/review.py --demo
python -I -B -S scripts/review.py examples/hold.json
```

Use the [local example](../examples/review.json) for the exact `assignment-cut/1` fields. Replace the file argument with a permitted local copy. The caller supplies current rights. Run only on inputs already permitted for this audience. Keep the JSON report private. A review is advice, never execution authority.

Supply an as-of tick, one immutable assignment per change tick, integer USD cents and at most one current rights record per assignment. Rights include the start and exclude the end. An approval issued before its assignment cannot cover it.

## Independent check

At 12 the newest owner is central, while east is the last eligible assignment. Keep the $427.50 quote on hold for A2. At 16 even the earlier permission is expired.

Compare the [hold input](../examples/hold.json) and [expected results](../examples/review.expected.json) with the `result` object. A malformed contract stops with exit 2.

The operator may request another assignment. Revalidate the new owner and suppression before any action. Never fall back to an old authority.

## Version and terms

Review v1 adds the second local entry point. The [original input](input.md) and runner remain separate. The [unit terms](../LICENSE) and parent distribution review still apply. This unit is held for private evaluation.
