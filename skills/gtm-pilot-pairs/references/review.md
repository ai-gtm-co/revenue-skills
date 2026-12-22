# Do the proposed pairs share a decision maker?

For an experiment lead before exposure. The review refuses outcome fields and never estimates lift.

```sh
python -I -B -S scripts/review.py --demo
python -I -B -S scripts/review.py examples/hold.json
```

Use the [local example](../examples/review.json) for the exact `pair-register/1` fields. Replace the file argument with a permitted local copy. The caller supplies current rights. Run only on inputs already permitted for this audience. Keep the JSON report private. A review is advice, never execution authority.

Use frozen pair IDs with two distinct branch IDs each and an independently checked branch-to-parent mapping. A missing parent is unresolved. Supply all proposed pairs to find repeated parents across pair boundaries.

## Independent check

Give E and W the same parent. The report identifies both branches, their pair and the shared parent. Moving W into another pair does not remove the dependency.

Compare the [hold input](../examples/hold.json) and [expected results](../examples/review.expected.json) with the `result` object. A malformed contract stops with exit 2.

The experiment lead may group at a higher level for shared staff. Previously exposed arms cannot be repaired by relabelling outcomes.

## Version and terms

Review v1 adds the second local entry point. The [original input](input.md) and runner remain separate. The [unit terms](../LICENSE) and parent distribution review still apply. This unit is held for private evaluation.
