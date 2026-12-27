# Which process deserves a shadow test?

A shift lead wants to reduce repeat transfers without increasing late completions. A desk lead needs a source for each renewal answer. A controller needs to know when an export is incomplete. Use the [fictional inventory](../examples/pilot/inventory.json) to compare six choices per task. Every decision stays advisory. No human review, adoption, savings or live access has been verified.

## Run from the common parent

Use Python 3.12 with trusted Revenue Skills, Forecast Backtest and Sales Claim Checker checkouts containing this preview. The [runner](../pilot.py) imports code from the selected directories. In a flat layout use `revenue-skills/pilot.py` and keep `--tools-dir .`. No network, model, package installation or real records are needed.

~~~powershell
$p = 'ai-gtm-co/revenue-skills/pilot.py'
$sheet = python -I -B -S $p --tools-dir . --blind | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Review inputs failed' }
$sheet.packet.designs
$sheet.packet.cases.dispatch.simulations.assist
$sheet.ballot | ConvertTo-Json -Depth 6
~~~

### Two independent reviews

Give two reviewers separate copies of the same blind output only. Withhold this guide, source code, default memo and each other's answers. Reviewers see the process descriptions, observations, simulations, readiness checks and the same six options. Ask each to choose the least disruptive option that meets the objective and explain which gate or assumption would reverse that choice.

Each reviewer returns only the completed `ballot` object as UTF-8 JSON in separate private storage. Preserve the packet digest, supply a distinct role alias in `reviewer`, and fill every `choice` and `reason`. Use eliminate, simplify, standardize, assist, automate or defer. Keep the original responses. After both are final, compare the two files using their actual paths.

~~~powershell
python -I -B -S $p --tools-dir . --compare $left $right
~~~

Report exact matches divided by total processes. Read both reasons for each disagreement. Separate unclear eligibility or threshold wording from differing judgments about risk. Clarify the rubric and repeat on fresh cases before scaling.

Keep the blind packet with both ballots. Its digest covers the observations, assumptions, source status and results. The packet's `edition` records SHA-256 hashes of the inventory file and the three pilot scripts. Changing even the formatting of those files requires a fresh review. Missing answers and identical aliases also fail. Aliases and hashes cannot establish independence or real blinding. The [checks](../checks/check_pilot.py) use fabricated ballots only.

### Inspect the proposed decision

~~~powershell
$r = python -I -B -S $p --tools-dir . | ConvertFrom-Json
$r.memos.dispatch.claims.economics.value
$r.memos.lookup.readiness.access
$r.memos.close.controls | Format-Table
$r.memos.dispatch.pilot
python -I -B -S $p --tools-dir . --choose dispatch=automate --choose lookup=defer
python -I -B -S ai-gtm-co/revenue-skills/checks/check_pilot.py --tools-dir .
~~~

An override changes the design, costs and capacity test for that process. Unspecified processes retain the illustrative proposals. Exit 0 means a report was produced, including holds. Exit 2 means invalid inputs or missing tools. The CLI writes JSON to stdout only.

| Process | Observed in the fictional source | Illustrative decision |
| --- | --- | --- |
| Dispatch | The [inbound observation](inbound.md#read-the-report) describes five routine leads and L4 with two transfers. E3 was logged late. | Assist in shadow only. One of six has repeat transfers. Test the draft against the shift lead's decision. |
| Lookup | Three of ten [answer rows](../examples/reliability/answers.json) have no reference, including a forbidden request. | Hold standardization. Confirm rights, test refusal, address exceptions and reserve capacity. Conservative cash is negative. |
| Close | Four of thirteen [original cuts](../examples/quarter/register.json) have only one page. Later recovery leaves the original history intact. | Defer. Assign an owner and reconcile missing records. Thirteen planned cases also fall short of the adoption sample. |

Dispatch uses a reviewed transcription of the observed paragraph. The other two counts come from the cited JSON fields. No dispatch simulation, forecast or retrieval trial is counted as observed staff time. Discovery entries are editable fictional assumptions. The counts describe small, different populations and cannot estimate production rates.

### Challenge the dispatch proposal

Run the same command with `--choose dispatch=standardize`. Both standardization and assistance qualify for shadow review in this example. At 240 fictional cases, the conservative projection for a checklist is $15.20 net cash and eight hours of review. Assistance projects $18.20 and twelve hours of review. The extra $3 excludes the cost of staff time. Ask whether the shift lead can spare four more hours and what evidence would justify using them. With only 600 review minutes available, the checklist still fits and assistance goes on hold.

## Readiness and stopping rules

Each gate scores one or zero. Inspect the remediation and retest on every zero. Require an objective, named owner, complete original records, explicit rights, tested manual control, at most 20% exceptions, enough owner minutes for conservative review and at most eight staff hours of change. A null reference is a recorded exception, including when abstention is correct. Missing ownership or rights always holds the process. Use `--inventory PATH` on a separate fictional copy to rehearse a repair. A text objective and checked boxes need independent human verification.

The fictional model uses one 90-day period and integer USD cents. Volume is projected cases. Review minutes consume capacity. Cash equals baseline error expense less residual error expense, operating cost and one setup outlay. For assistance at 240 cases the central and conservative break-even counts are 124 and 198. The adverse case never recovers setup and needs 480 extra minutes. Only a non-deferred choice with all gates passing, positive central and conservative cash and nonnegative capacity in both can reach SHADOW_REVIEW. Deployment remains blocked.

Use the memo's day 30, 60 and 90 checkpoints. The operator keeps every manual decision authoritative. Stop immediately on lost access, ownership or evidence, unsafe output, excess errors or budget breach. Recheck cash when assumptions change. Require at least 16 paired reviews among the first 20 consecutive eligible cases by day 90. Stop on failure or an incomplete sample. Follow the per-process fallback and rollback instructions before any retest.

The source register checks exact bytes against reviewed digests. For a withdrawal exercise point `--evidence-dir` at a temporary directory mirroring the three cited paths relative to Revenue Skills. Omit one file or change a byte. Inspect flags on the affected observation and disposition. Independent simulation stays visible. A missing or changed `--assumptions PATH` instead withdraws all cost projections and dispositions. Restore the trusted edition and repeat. These checks cannot authenticate the operator or establish data rights.

## Advisory worksheets

Copy one row per task into private working notes. Keep observations, assumptions and unknowns in separate fields.

| Stage | Complete before proceeding |
| --- | --- |
| Discovery | Task ___ · trigger and end ___ · objective and guardrail ___ · owner ___ · source, cut and population ___ · missing and exceptional IDs ___ |
| Solution design | Chosen option ___ · rejected alternative and reason ___ · human checkpoint ___ · volume ___ · setup and unit cost ___ · review minutes ___ · training hours ___ |
| Governance review | Permitted purpose and expiry ___ · steward ___ · refusal test and evidence ___ · blockers ___ · remediation owner and retest date ___ |
| Deployment rehearsal | Day 30 baseline and restore test ___ · day 60 paired log ___ · day 90 adoption numerator and denominator ___ · stop owner ___ · manual queue and rollback verification ___ |
| Benefits tracking | Period ___ · baseline and residual error expense ___ · gross and review minutes ___ · actual outlays ___ · scenario variance ___ · unknowns ___ · continue or stop and why ___ |
