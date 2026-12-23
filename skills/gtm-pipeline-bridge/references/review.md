# Can the two reporting paths both be true?

For a reporting owner validating a changed definition. Use the original bridge for ordinary stock and flow under a single definition.

```sh
python -I -B -S scripts/review.py --demo
python -I -B -S scripts/review.py examples/hold.json
```

Use the [local example](../examples/review.json) for the exact `weekly-review/1` fields. Replace the file argument with a permitted local copy. The caller supplies current rights. Run only on inputs already permitted for this audience. Keep the JSON report private. A review is advice, never execution authority.

Read one `weekly-review/1` receipt. It contains dated UTC cuts, USD cents, complete paired rows, declared bases, normalized source hashes and a SQLite control or an explicit block. The saved examples are the synthetic outputs from a separate weekly close. No sibling import is needed. Keep the source exports for verification.

## Independent check

The opening rule shows a $2,000 decline and an $8,000 rule change. The alternative shows a $3,000 increase and a $3,000 rule change. Both explain the $6,000 headline. Adding the interaction again would overstate it. A one-cent discrepancy fails the check.

Compare the [hold input](../examples/hold.json) and [expected results](../examples/review.expected.json) with the `result` object. A malformed contract stops with exit 2.

The owner can select which comparable movement leads the meeting. An incomplete population requires a new export. The arithmetic check cannot authenticate supplied hashes.

## Version and terms

Review v1 adds the second local entry point. The [original input](input.md) and runner remain separate. The [unit terms](../LICENSE) and parent distribution review still apply. This unit is held for private evaluation.
