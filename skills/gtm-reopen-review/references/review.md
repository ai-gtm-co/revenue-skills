# Does a restriction follow the account?

For an internal backlog owner after a territory change. Do not use this record as a contact list.

```sh
python -I -B -S scripts/review.py --demo
python -I -B -S scripts/review.py examples/hold.json
```

Use the [local example](../examples/review.json) for the exact `restrictions/1` fields. Replace the file argument with a permitted local copy. The caller supplies current rights. Run only on inputs already permitted for this audience. Keep the JSON report private. A review is advice, never execution authority.

Supply one account, current tick and its authoritative event history. Territory controls ownership. Rights controls suppression and a separate release naming a specific active suppression. Exact redelivery is inert. Changed duplicates and ambiguous timestamps are invalid.

## Independent check

At tick 10 West owns the account and S1 is still active. At 14 the rights release permits a separate reassessment. Change its issuer to territory and S1 still blocks the review.

Compare the [hold input](../examples/hold.json) and [expected results](../examples/review.expected.json) with the `result` object. A malformed contract stops with exit 2.

The owner may keep work closed for lack of demand. A new owner cannot lift a suppression. Interest and outreach permission need separate evidence.

## Version and terms

Review v1 adds the second local entry point. The [original input](input.md) and runner remain separate. The [unit terms](../LICENSE) and parent distribution review still apply. This unit is held for private evaluation.
