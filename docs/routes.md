# Connected revenue reviews

Choose a route by the decision you need. Place trusted copies of the listed repositories beside `revenue-skills` under their exact repository names. The runner executes their local code. It never downloads a repository or runs commands supplied by an input packet.

| Route | Review order |
| --- | --- |
| `correction` | [deal-triage](https://github.com/samuelgtm/deal-triage) → [approval-graph](https://github.com/MotiveGraph/approval-graph) → [delivery-recovery](https://github.com/MotiveGraph/delivery-recovery) |
| `inbound` | [lead-routing](https://github.com/samuelgtm/lead-routing) → [deal-triage](https://github.com/samuelgtm/deal-triage) → [approval-graph](https://github.com/MotiveGraph/approval-graph) |
| `pipeline` | [crm-diff](https://github.com/samuelgtm/crm-diff) → [weekly-close](https://github.com/ai-gtm-co/weekly-close) → [forecast-backtest](https://github.com/ai-gtm-co/forecast-backtest) |
| `outbound` | [sales-claim-checker](https://github.com/samuelgtm/sales-claim-checker) → [reply-desk](https://github.com/ai-gtm-co/reply-desk) → [delivery-recovery](https://github.com/MotiveGraph/delivery-recovery) |
| `terms` | [deal-desk](https://github.com/MotiveGraph/deal-desk) → [wait-or-act](https://github.com/MotiveGraph/wait-or-act) → [approval-graph](https://github.com/MotiveGraph/approval-graph) |
| `quality` | [revenue-skills](https://github.com/ai-gtm-co/revenue-skills) → [crm-diff](https://github.com/samuelgtm/crm-diff) → [weekly-close](https://github.com/ai-gtm-co/weekly-close) |

## Trace a correction

Run from Revenue Skills with Python 3.12. Install the runtime listed by each tool. Routes containing JavaScript tools also use Node.js 22.18.

```sh
python -I -B -S connect.py describe
python -I -B -S connect.py init correction ../case
python -I -B -S connect.py run correction ../case --save ../review.json
```

The starter uses fictional evidence. For a live review replace `approval-graph/queue.json`, `register.json` and `readback.json` together under the case folder. Set the staffing and time in `controls.json`. Deal Triage schedules the queue. Approval Graph reads the same queue and the correction to identify dependent approvals. Delivery Recovery rehearses a lost reply from the exact same readback. A successful recovery rehearsal leaves the territory hold in place.

## Run a weekly review

```sh
python -I -B -S connect.py init pipeline ../week
python -I -B -S connect.py run pipeline ../week --save ../week-review.json
```

Replace every starter file before using supplied evidence. Each tool has its own folder and independent controls. For a saved column mapping, place `weekly-close.columns.json` or the corresponding tool name in the packet root next to `controls.json`. Match populations and dates before interpreting results together.

The other routes organize independent reviews into one ordered work list. They do not infer identity, generate missing approvals or convert one tool’s result into another tool’s evidence. For example, a forecast comparison needs history beyond a pair of snapshots.

Read `actions` for owner assignments, `steps` for full results and `pending` for skipped reviews. A hold persists across subsequent checks. Invalid or unverified input stops the route. Exit codes follow [the agent interface](agent-run.md). Every path ends in review. No messages, reservations or CRM writes occur.
