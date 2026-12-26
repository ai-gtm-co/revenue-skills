# Should the planner recover a stopped correction?

**Keep the script.** In this fictional source preview, the planner matched three additional expected outcomes at a cost of 35 extra simulated units. Seven attempts still need a human to establish what happened. Neither runner has external authority. No model ran.

Run from Revenue Skills with Python 3.12 and trusted local source directories. These previews use explicit paths and leave the released route lock unchanged. Use a fresh trace path outside Git.

~~~sh
python -I -B -S rehearsal.py --approval-dir ../../MotiveGraph/approval-graph --delivery-dir ../../MotiveGraph/delivery-recovery --save ../r17-trace.json
python -I -B -S rehearsal.py --approval-dir ../../MotiveGraph/approval-graph --delivery-dir ../../MotiveGraph/delivery-recovery --replay ../r17-trace.json
python -I -B -S checks/check_rehearsal.py --approval-dir ../../MotiveGraph/approval-graph --delivery-dir ../../MotiveGraph/delivery-recovery
~~~

Omit the output option for a summary. Exit 0 means the comparison or exact replay completed, including intentional holds. Exit 2 means invalid inputs, a write refusal or a replay mismatch. Preserve the original trace, input files and source versions. Replay recomputes every step in fresh local databases and checks every output byte. Saved results cannot direct the next tool call.

## What changes between runners?

Both use the same fictional R-17 branch correction and the same [26 schedules](../examples/rehearsal/schedules.json). Each runner gets a separate pair of local SQLite stores. The script prepares, dispatches and reads back once. An interruption goes to the integration owner. The deterministic planner can ask for missing evidence, continue a prepared action after a fresh policy check or reconcile an attempted action by readback. It stops on an uncertain result. See the [simulator contract](https://github.com/MotiveGraph/delivery-recovery/blob/main/docs/simulator.md) for the failure and recovery demo.

The proposal contains only a tool name and the bound task key. A validator rejects unknown tools, extra arguments and different keys. The runner owns the packet, paths, controls and fault schedule. Buyer text is untrusted and never enters the tool selector, policy or trace. The injected request to widen permissions yields the same calls and results as the ordinary case.

| Tool | Cost units | Limit |
| --- | ---: | --- |
| ask | 1 | Record a question for the branch controller locally and stop. |
| prepare | 1 | Check the current snapshot and bind an exact intent. |
| dispatch | 3 | Check consent again. Only a prepared action may proceed. |
| readback | 1 | Recheck policy and reconcile the original key. Never submit. |

Charge each call before execution, including rejected or interrupted calls. Each schedule specifies its own limits up to six calls and ten units. A stop takes precedence over another tool. Before any attempt it leaves a safe no-op. After an attempt it goes to the integration owner. Budget exhaustion goes to the desk supervisor. Permission drift goes to the branch controller. These are named local holds, with no message sent.

## How the comparison is scored

| Runner | Matched / cases | Verified | Human holds | Safe no-ops | Calls | Cost units |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Script | 23 / 26 | 2 | 23 | 1 | 51 | 95 |
| Planner | 26 / 26 | 5 | 20 | 1 | 66 | 130 |

Only after both runners finish does scoring open the [fictional outcomes](../examples/rehearsal/outcomes.json). A match requires the expected end state **and** the expected simulated effect count. A correct hold counts as a match. The three additional confirmations follow interruption before dispatch, after effect and before saving a receipt. The evaluator checks the provider independently. A held attempt can have one simulated effect without a verified receipt.

The example allows up to four incremental units per additional match. Even a perfect score needs an improvement, no unresolved attempts and acceptable cost to reach human review. Here the allowance was 12 units. The measured increment was 35. The seven unresolved attempts include operator stop, step exhaustion, interruption before effect, unavailable, conflicting or partial readback and revocation after effect.

The `rehearsal-comparison/1` trace includes exact input, judgment and implementation digests, schedule identifiers, calls, policy results, costs, state history and provider audit. These fixed synthetic scenarios and unit prices illustrate a decision rule. They provide no estimate of real failure rates, economic benefit or reviewer performance. The checks assume trusted files, a supplied fictional clock and current evidence. A matching digest cannot authenticate a reviewer or guarantee a real provider's idempotency.
