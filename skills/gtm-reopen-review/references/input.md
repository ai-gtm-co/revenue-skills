# One operating window

Use UTF-8 JSON matching [the example](../examples/window.json). Exact keys only. Money is in whole units of one currency. Units of capacity can represent technician shifts, review blocks or dock slots. All consume the same resource and must fit this window. Split only genuinely independent decisions.

| Field | Meaning |
|---|---|
| version, currency, as_of | gtm.reopen/1, three uppercase currency letters and a date YYYY-MM-DD |
| capacity, committed | Integers from zero to 200. The latter is unavailable throughout. Keep binding obligations out of the request list |
| setup_budget | Maximum total change spend, up to 10¹². Cost is incremental for this window |
| realization_bps | Planning assumption from 0 to 10000. 8000 means 80% of reinstated contribution materializes. It has no effect on the active backlog |
| changes | Zero to ten entries with distinct id, integer cost, clearance (cleared, blocked or unknown) and exclusive until date |
| requests | One to 100 requests. Each has unique id, kind (open or declined), permission (permitted, suppressed or unknown for this review), exclusive until, evidence (reviewed source ID or null) and paths |
| paths | One to eight alternatives with unique id within the request, units from 1 to 200, integer contribution from 1 to 10¹⁰ and requires (distinct change IDs). Open paths require no changes. Each declined path needs at least one |

Use pseudonyms, short ASCII IDs and source references that the owner can actually open. Contribution is after ordinary fulfillment cost and before shared setup. All terms within a path have to be simultaneously feasible. A customer rejecting contact, an expired case, missing evidence or an uncleared change cannot be bought through a higher value. Omit records lacking permission to process at all. A permitted analysis grants no permission to reach out.

## How to read the result

The tool holds fixed work aside and chooses at most one alternative per request. Each setup cost is paid once across all selected paths. A schedule produces a line, retained contribution minus total setup plus realization times recovered contribution. It can also leave capacity unused. Every rational output is given as numerator and denominator.

**Baseline** is the strongest schedule from currently open requests. **Selected** is the single plan at the assumed share. **Displaced** contains open requests that drop from that baseline. The tool computes the full upper envelope on [0,1]. At a crossing prefer lower dependence on revived demand, lower spend, fewer units, fewer requests and finally lexical path order. The first interval includes zero. Each later interval is open on the left and closed on the right.

- firstStrictGainAbove is the greatest share where waiting still wins, or null if no gain is possible.
- breakEvenLocked is where the selected fixed plan ties the baseline, or null when nothing is reopened. The selected plan may still be inferior to another investment there.
- lockedGainIfZero assumes setup was paid and displaced work cannot be recovered. Future reoptimization would be a different experiment.

At 80% the sample selects the night shift and rig for $5,000 together. It displaces $9,000 and earns $20,800 before setup. Its gain is $6,800. At 50% that same commitment loses $1,000 against current work, even though a mobile setup chosen in advance at 50% gains $500. Do not credit the team with hindsight.

## Why pruning is exact

Process requests once in a fixed order. At a given step two incomplete plans using the same units and the same activated set admit exactly the same future actions and incremental charges. Every continuation adds the same line to each. A line never optimal on the entire interval at that state cannot become necessary later. The runner sorts by slope, merges equal slopes and removes intermediate lines whose intersections are out of order using rational arithmetic.

Runs stop above 600,000 candidate transitions. No approximate schedule is returned. A single common realization factor is a stress assumption. It cannot estimate demand from past refusals, resolve overlapping buyers, represent multiple resources, model timing options or validate causality. Reconsider if any of those conditions governs the answer.
