# Did a correction change the renewal flag?

For a renewal owner reviewing one observation lineage. A change in the alert does not establish churn or authorize outreach.

```sh
python -I -B -S scripts/review.py --demo
python -I -B -S scripts/review.py examples/hold.json
```

Use the [local example](../examples/review.json) for the exact `signal-correction/1` fields. Replace the file argument with a permitted local copy. The caller supplies current rights. Run only on inputs already permitted for this audience. Keep the JSON report private. A review is advice, never execution authority.

Supply the as-of date, renewal date, threshold in basis points and maximum age in days. Use a single dated observation and successive corrections with the same effective date, strictly increasing known dates and explicit predecessor IDs. State the inclusive telemetry coverage window.

## Independent check

On 13 November the 2,850-point drop exceeds the 2,000-point threshold. On 14 November a correction to 750 clears it. Age is measured from 6 November. By 20 November both coverage and freshness fail.

Compare the [hold input](../examples/hold.json) and [expected results](../examples/review.expected.json) with the `result` object. A malformed contract stops with exit 2.

Review earlier if renewal terms demand it. A correction cannot make old telemetry fresh. Next review is bounded by renewal, the coverage boundary and signal age.

## Version and terms

Review v1 adds the second local entry point. The [original input](input.md) and runner remain separate. The [unit terms](../LICENSE) and parent distribution review still apply. This unit is held for private evaluation.
