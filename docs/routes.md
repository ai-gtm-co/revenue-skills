# Connected revenue reviews

From a complete Revenue Skills checkout in a writable parent folder, run one command.

```sh
python -I -B -S setup_routes.py all
```

Use Python 3.12 or newer. The full set also needs Node.js 22.18 or newer. Setup checks the runtimes, downloads only missing public sources from GitHub and verifies their contents against [pinned revisions](../tools/routes.lock.json). It creates 11 sibling source folders. It never installs system packages or replaces an existing checkout. A mismatch means you should keep your existing work and use a clean parent folder. Each project retains its own terms.

For one route use `python -I -B -S setup_routes.py correction`. Append `--check` for a local check with no downloads. To update a manually maintained checkout, review the selected revision yourself. The runner executes local code in the sibling folders you trust.

[Download the offline explorer](../Explorer.html) · [Blank CSV files and field guides](templates.md)

## Choose the decision

The diagrams show the review order. Only the correction route shares source files automatically. The other five bring independent findings together in one report. An arrow never grants approval.

### Correction

**A corrected office changes an approval**

```mermaid
flowchart TD
    A["Deal Triage<br/>Schedule the dispute"]
    B["Approval Graph<br/>Trace affected approvals"]
    C["Delivery Recovery<br/>Rehearse recovery"]
    A -->|Same queue| B
    B -->|Same readback| C
```

Territory operations checks who can review the case. The approval owner traces the correction before the integration owner tests recovery. The queue and readback are shared.

[Deal Triage](https://github.com/samuelgtm/deal-triage/blob/main/docs/starter.md) · [Approval Graph](https://github.com/MotiveGraph/approval-graph/blob/main/docs/starter.md) · [Delivery Recovery](https://github.com/MotiveGraph/delivery-recovery/blob/main/docs/starter.md)

`python -I -B -S connect.py example correction`

### Inbound

**Which inbound leads need an owner?**

```mermaid
flowchart TD
    A["Lead Routing<br/>Find fallback arrivals"]
    B["Deal Triage<br/>Allocate reviewers"]
    C["Approval Graph<br/>Check approvals"]
    A -.-> B
    B -.-> C
```

Reconcile lead references against a separately approved queue. A routing gap alone cannot establish ownership or justify an approval.

[Lead Routing](https://github.com/samuelgtm/lead-routing/blob/main/docs/starter.md) · [Deal Triage](https://github.com/samuelgtm/deal-triage/blob/main/docs/starter.md) · [Approval Graph](https://github.com/MotiveGraph/approval-graph/blob/main/docs/starter.md)

`python -I -B -S connect.py example inbound`

### Outbound

**Which follow-ups need to stop?**

```mermaid
flowchart TD
    A["Sales Claim Checker<br/>Check the source"]
    B["Reply Desk<br/>Respect contact stops"]
    C["Delivery Recovery<br/>Check delivery evidence"]
    A -.-> B
    B -.-> C
```

Use the current source permission, then inspect suppression evidence. Only rehearse recovery for an identified event with its original receipt.

[Sales Claim Checker](https://github.com/samuelgtm/sales-claim-checker/blob/main/docs/starter.md) · [Reply Desk](https://github.com/ai-gtm-co/reply-desk/blob/main/docs/starter.md) · [Delivery Recovery](https://github.com/MotiveGraph/delivery-recovery/blob/main/docs/starter.md)

`python -I -B -S connect.py example outbound`

### Pipeline

**Will the pipeline change survive review?**

```mermaid
flowchart TD
    A["CRM Diff<br/>Check the migration"]
    B["Weekly Close<br/>Explain the bridge"]
    C["Forecast Backtest<br/>Check the ranking"]
    A -.-> B
    B -.-> C
```

Confirm the same population and period across the migration and close. Evaluate the ranking separately on frozen history before reallocating review capacity.

[CRM Diff](https://github.com/samuelgtm/crm-diff/blob/main/docs/starter.md) · [Weekly Close](https://github.com/ai-gtm-co/weekly-close/blob/main/docs/starter.md) · [Forecast Backtest](https://github.com/ai-gtm-co/forecast-backtest/blob/main/docs/starter.md)

`python -I -B -S connect.py example pipeline`

### Quality

**Can this export support a close?**

```mermaid
flowchart TD
    A["Revenue Skills<br/>Check membership"]
    B["CRM Diff<br/>Reconcile the migration"]
    C["Weekly Close<br/>Verify the close"]
    A -.-> B
    B -.-> C
```

Compare the independent account register and migration roster before drawing a conclusion from a weekly bridge. Keep unresolved balances separate by currency.

[Revenue Skills](../docs/starter.md) · [CRM Diff](https://github.com/samuelgtm/crm-diff/blob/main/docs/starter.md) · [Weekly Close](https://github.com/ai-gtm-co/weekly-close/blob/main/docs/starter.md)

`python -I -B -S connect.py example quality`

### Terms

**Can a quote wait for a decision?**

```mermaid
flowchart TD
    A["Deal Desk<br/>Price commitments"]
    B["Wait or Act<br/>Check the deadline"]
    C["Approval Graph<br/>Trace dependencies"]
    A -.-> B
    B -.-> C
```

Align the quote clock and response policy. Ask the approver to verify that the register covers those terms before relying on a review wave.

[Deal Desk](https://github.com/MotiveGraph/deal-desk/blob/main/docs/starter.md) · [Wait or Act](https://github.com/MotiveGraph/wait-or-act/blob/main/docs/starter.md) · [Approval Graph](https://github.com/MotiveGraph/approval-graph/blob/main/docs/starter.md)

`python -I -B -S connect.py example terms`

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
