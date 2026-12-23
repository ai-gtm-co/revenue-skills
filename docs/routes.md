# Connected revenue reviews

From a complete Revenue Skills checkout in a writable parent folder, run one command.

```sh
python -I -B -S setup_routes.py all
```

Use Python 3.12 or newer. The full set also needs Node.js 22.18 or newer. Setup checks the runtimes, downloads only missing public sources from GitHub and verifies their contents against [pinned revisions](../tools/routes.lock.json). It creates nine sibling source folders. It never installs system packages or replaces an existing checkout. A mismatch means you should keep your existing work and [install into a new folder](upgrade.md). Each project retains its own terms.

For one route use `python -I -B -S setup_routes.py correction`. Append `--check` for a local check with no downloads. To update a manually maintained checkout, review the selected revision yourself. The runner executes local code in the sibling folders you trust.

[Download the offline explorer](../Explorer.html) · [Blank CSV files and field guides](templates.md)

## Choose the decision

Read each diagram as a series of checks. Inbound and terms run two checks inside one tool, followed by Approval Graph. Correction shares a queue and a readback. Outbound, pipeline and quality each collect separate findings. No result authorizes a write.

[Moving from an earlier installation](upgrade.md) · [Agent commands](agent-run.md)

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

[Deal Triage](https://github.com/samuelgtm/lead-routing/blob/main/deal-triage/docs/starter.md) · [Approval Graph](https://github.com/MotiveGraph/approval-graph/blob/main/docs/starter.md) · [Delivery Recovery](https://github.com/MotiveGraph/delivery-recovery/blob/main/docs/starter.md)

`python -I -B -S connect.py example correction`

### Inbound

**Which fallback arrivals have a staffed case?**

```mermaid
flowchart TD
    subgraph LR1["Lead Routing"]
        A["Replay territory coverage"] -->|Confirmed lead and case links| B["Deal Triage"]
    end
    B -->|Same queue export| C["Approval Graph"]
```

[Lead Routing and Deal Triage](https://github.com/samuelgtm/lead-routing/blob/main/docs/combined.md) share one packet in `lead-routing/`. Supply the identical queue export as `lead-routing/branch-queue.json` and `approval-graph/queue.json`. The latter also needs an independently prepared [readback and register](https://github.com/MotiveGraph/approval-graph/blob/main/docs/bring-your-data.md). The route stops if the queue files differ. A staffed case remains on hold until the required evidence is reviewed.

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

**Can the seller wait for a reply without losing the fallback?**

```mermaid
flowchart TD
    subgraph DD["Deal Desk"]
        A["Price commitments"] -->|Current quote and clock| B["Wait or Act"]
    end
    B -.-> C["Approval Graph"]
```

[Deal Desk](https://github.com/MotiveGraph/deal-desk/blob/main/docs/combined.md) reads `deal-desk/approvals.csv` and `deal-desk/policy.json`. The clock, contribution values and expiry must agree. The [approval register](https://github.com/MotiveGraph/approval-graph/blob/main/docs/starter.md) is separate evidence. The owner must establish whether it covers the offer.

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

Outbound, pipeline and quality organize independent reviews into one ordered work list. They do not infer identity, generate missing approvals or convert one tool’s result into another tool’s evidence. For example, a forecast comparison needs history beyond a pair of snapshots.

Read `actions` for owner assignments, `steps` for full results and `pending` for skipped reviews. A hold persists across subsequent checks. Invalid or unverified input stops the route. Exit codes follow [the agent interface](agent-run.md). Every path ends in review. No messages, reservations or CRM writes occur.
