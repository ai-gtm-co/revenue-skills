# Minimum useful question input

Use [the market schema](market.schema.json) and [the worked input](../examples/input.json). `market` specifies up to 12 worlds, 16 proposed actions, 16 proofs, 10 resources and eight views. `target` is a gross integer value in the same units as each action value. Optional `extra` lists positive resource additions to test. One group admits at most one action. Values may be negative. `null` means physically impossible. List the actions, views and answer vectors in the owner’s declared order. Use preexisting holds for committed units. Every allowed answer branch must have the requested `minCell` number of model worlds. That constraint provides no individual privacy guarantee.

`floor` maximizes the lowest supported value, breaking ties by weighted mean. `mean` reverses these priorities. Costs and resource use are distinct. Gross answer-class bounds ignore timing, access and fees. The executable tree includes all three. Before any real use, obtain the missing guarantees or add cases for silence, stale data and parallel demand.

## Protected mode

[protection.json](../examples/protection.json) is a separate owner-approved file with exactly five fields. Keep `version` equal to `gtm.protection/1`. Bind `market` and `revision` to the supplied input. `netFloor` is the minimum after all observation fees. `together` lists up to 12 distinct unordered pairs of different known world IDs. Each pair must produce the same full sequence of questions and answers. The ordinary gross `target` and `extra` scenarios in the input do not override these requirements. Never put protection fields in the economic input.

For the sample, the first rule alone permits checking Cedar for a $13,500 floor. The second alone permits Harbor. Together they conflict. Options represent distinct coarsest attainable groupings of conversations, with one verified example per grouping. First questions can repeat if later branches differ. Count the classes of answers separately from the number of calls.

- `READY` returns first-step options under these rules. Each floor is a feasible witness. Neither the highest listed value nor the fewest classes identifies a unique best plan.
- `PROTECTED` gives the one-based positions of a smallest conflicting subset of the rules and zero options. Removing that subset is not a recommendation.
- `INFEASIBLE` means even removing all named pair rules cannot meet the net amount. There is no meaningful forced-pair count in this case. A validation or search-limit error is a separate stop condition.

The check covers deterministic conversations inside the declared scenarios. It cannot establish confidentiality across sessions, prior knowledge, missing cases or side channels. The local calculation grants no authority to transmit anything.

## Example files

- [input.json](../examples/input.json)
