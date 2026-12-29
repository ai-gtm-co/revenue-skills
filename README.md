<h1><picture>
  <source media="(max-width: 600px)" srcset="docs/cover-small.svg">
  <img src="docs/cover.svg" width="1200" alt="Revenue Skills · 121 GTM skills, 29 playbooks and 8 packs for revenue teams.">
</picture></h1>

**[Download Revenue Skills v0.4.0 (ZIP)](https://github.com/ai-gtm-co/revenue-skills/releases/download/v0.4.0/revenue-skills-0.4.0.zip)** · [Latest published release](https://github.com/ai-gtm-co/revenue-skills/releases/tag/v0.4.0)

## Which deal is overdue?

Check five fictional deals before a pipeline call. Both checks run offline with Python 3.12 and its standard library. You need no account or companion downloads.

Extract the entire ZIP into a new, writable folder outside Git. Open a terminal in the extracted `revenue-skills` folder that contains `ops.py`.

**1. Check the original dates.** Run this on the [five-row example](examples/workspace/opportunities.csv) included in the ZIP.

```sh
python -I -B -S ops.py triage examples/workspace/opportunities.csv --as-of 2026-12-01 --out ../review.csv
```

Expect **`HOLD` (exit 3)** and `"flagged_rows": 1`. Open `../review.csv`. It lists row 3, deal **D12**, owner **S1**, with the issue `past_close`. The deal is still open and its November 28 close date has passed. Ask S1 to confirm the stage and next buyer commitment before moving the date.

**2. Test a revised date.** In a text editor, open `examples/workspace/opportunities.csv`. On the line starting with `D12,`, change only `CloseDate` from `2026-11-28` to `2026-12-01`. Save a copy as `revised.csv` beside `review.csv`. Leave the original untouched and run the same check for December 1.

```sh
python -I -B -S ops.py triage ../revised.csv --as-of 2026-12-01 --out ../recheck.csv
```

Expect **`REVIEW` (exit 0)** and `"flagged_rows": 0`. The new `../recheck.csv` contains only the header. D12 is now due **on** the review date. An open deal triggers `past_close` only when its close date is earlier.

Both runs count four open deals and one closed win. Both report `"population": "UNVERIFIED"` because the CSV alone cannot establish that every deal was exported. Keep the coverage summary with each report. Use fresh output filenames if you repeat the exercise.

<details>
<summary>More meeting reviews and comparisons (main only)</summary>

Extract the [main source ZIP](https://github.com/ai-gtm-co/revenue-skills/archive/refs/heads/main.zip) separately from v0.4.0. Run commands from the folder containing `ops.py`. The first three reviews, [decision benchmark](docs/benchmark.md) and [overnight shift](docs/overnight.md) need only Python 3.12 and Revenue Skills.

| File in hand | Start here | First useful answer |
| --- | --- | --- |
| One opportunity report | [Prepare my pipeline call](docs/pipeline-call.md) | Which dates slipped past and which questions belong to each owner? |
| One raw lead list | [Prepare inbound standup](docs/standup.md) | Who has a listed owner and which restrictions or ID conflicts need attention? |
| Two dated exports | [Explain the week](docs/week.md) | How much moved under the same stage rule, and what disappeared? |

```sh
python -I -B -S ops.py pipeline examples/call-review/opportunities.csv --as-of 2027-01-15 --out ../call.json
```

**Three overdue deals in four eligible rows.** The [nine-row example](examples/call-review/opportunities.csv) returns HOLD (3) and saves the private review. Row 2 shows a missed close date and a past next step. Ask Desk-East what happened before changing either date. Missing currency can limit financial coverage while leaving the date check available.

> Use the pipeline example, then inspect my export. Show which checks covered which rows. Keep duplicates with operations, preserve contact restrictions and draft separate internal questions for each confirmed owner. Leave the CRM untouched.

Choose a new output path outside all repositories. Keep team files private. [Ask a coding agent](docs/agent-tasks.md) · [Repeat the review](docs/recurring.md) · [Map custom headers](docs/operations.md) · [See all 121 skills](CATALOG.md)

**Try a decision with fictional data.** Run `python -I -B -S doctor.py attendance`. April has no events, but adding USD 10 to April spend raises the overall cost per attendee from USD 230 to USD 240. Attendance stays at one. For all three comparisons, [set up the pinned source ZIPs](docs/first-run.md) and run this offline from Revenue Skills.

~~~sh
python -I -B -S doctor.py
~~~

The doctor verifies the files before running any example. Expect two deliberate holds and a final PASS. [Give a coding agent the comparison task](docs/first-run.md#ask-a-coding-agent).

| Question | What to change | Source needed |
| --- | --- | --- |
| [What did each confirmed attendee cost?](docs/attendance.md) | Increase spend in a period with no events and check the overall cost. | Revenue Skills · five CSV exports or one JSON file |
| [Which seat count was known at the time?](https://github.com/samuelgtm/crm-diff/blob/a974586b378e732b081a86857233e040e953a78a/docs/correction.md) | Move the recording cutoff by one second without changing the effective date. | CRM Diff |
| [Can R-17 move from north to west?](docs/portable.md) | Withdraw consent and see who must review the hold. | Revenue Skills, Approval Graph and Delivery Recovery |

For a recurring close, [verify the export job and roster](docs/intake.md) before comparing weeks. The date you supply cannot establish when the source was captured. [Prepare a seller handoff](docs/team.md#prepare-a-dated-handoff) through the next meeting. For campaign reviews, [check holds, full results and register freshness](docs/marketing.md). Keep reports private and review the decision even when a command finishes successfully.

</details>

[Map your export](docs/operations.md) · [Plan a seller's day](STARTER.md#fit-a-sellers-work-around-a-meeting) · [Install a role](TEAMS.md#start-small-with-a-role) · [Review a weekly close](docs/team.md) · [Open the offline desk](docs/desk.md) · [Find a skill](CATALOG.md)

**121 standalone skills.** Give an agent a complete folder and one decision to prepare. Of the 116 executable reviews, 105 can read your CSV exports and 11 use specialist inputs. The agent commands for question planning and policy review also require Node.js 22.18 or newer. Five more skills guide a human review. No account required. The tools can write local files. They never send a message or update a CRM.

> Use $gtm-lead-response to review the inbound desk. Who needs a person now? Separate overdue leads from those just reaching the target. Show the evidence for each decision.

[See the queue and its first human replies](docs/agents.md) · [Install a skill](#take-one-skill-to-work) · [Inspect all 121 requests](catalog.json)

| What is on your desk? | Decision to make | Start here |
| --- | --- | --- |
| A migration export | Which customer records need a steward before cutover? | [Data quality](skills/gtm-data-quality/SKILL.md) · [Migration](skills/gtm-crm-migration/SKILL.md) |
| A new campaign | Does the approval cover this creative, destination and flight? | [Creative clearance](skills/gtm-creative-clearance/SKILL.md) · [Campaign attribution](skills/gtm-campaign-attribution/SKILL.md) |
| An outbound sequence | Are the triggers independent? Are recipients getting too many touches? | [Signal lineage](skills/gtm-signal-lineage/SKILL.md) · [Sequence health](skills/gtm-sequence-health/SKILL.md) |
| A burst of inbound leads | Who has territory, capacity and permission to take each lead? | [Route audit](skills/gtm-route-audit/SKILL.md) · [Reply review](docs/reply-guides.md) |
| Two pipeline snapshots | What moved, what vanished and what did we know at the cutoff? | [Pipeline bridge](skills/gtm-pipeline-bridge/SKILL.md) · [Hindsight check](skills/gtm-hindsight-check/SKILL.md) |
| A renewal book | Which notice dates are close and where is an amendment missing? | [Renewal calendar](skills/gtm-renewal-calendar/SKILL.md) · [Expansion signals](skills/gtm-expansion-signals/SKILL.md) |

## Which renewal needs a decision first?

A February renewal can require action before a January renewal. The notice period changes the order. Try four accounts in a private folder outside Git with Python 3.12.

~~~sh
python -I -B -S gtm.py workspace examples/renewal --at 2026-12-01T08:00:00-06:00 --out ../contracts
python -I -B -S gtm.py run-all ../contracts --recipe renewal --out ../notices
~~~

Open `../notices/renewals.csv`. A12 renews in February, but its 90-day notice was due November 3. A11 renews in January and has until December 26. A13 lacks a notice period, so the review stays `UNVERIFIED` (exit 4). Check the signed terms before relying on the order.

[Use your own exports](docs/team.md) · [Inbound](docs/team.md#inbound) · [Outbound](docs/team.md#outbound) · [Forecast](docs/team.md#forecast) · [Migration](docs/team.md#migration) · [Renewal](docs/team.md#renewal)

## Which deal gets the next review slot?

One seller has time to advance one of two opportunities. The larger deal has more at stake, but the answer also depends on the margin, the cost of acting and how quickly the buyer's odds change. Try the [interactive revenue desk](docs/desk.md) with Python 3.12 or newer.

~~~sh
python -I -B -S gtm.py dashboard --demo --out ../desk.html
~~~

Open the HTML locally. The fictional desk shows three pipeline snapshots, a seller worklist and thirteen proposals. Two edits are held, so the command exits 3 and saves the review. Select **Impact** to compare the two USD opportunities.

| Deal | Act now | Wait seven days | Modeled advantage |
| --- | ---: | ---: | ---: |
| D11 · Proposal | $9,930 | $8,112 | $1,818 |
| D13 · Discovery | $4,296 | $2,844 | $1,452 |

D11 leads by **$366 in expected contribution** under the [example assumptions](examples/desk/assumptions.csv). The desk keeps other currencies separate. Review the source evidence, inspect held changes and save a selection for a fresh check. Everything stays local.

[Build a desk from your exports](docs/desk.md#build-a-desk-for-your-team) · [Prepare draft actions](docs/desk.md#from-a-decision-to-a-draft) · [Check the calculation](docs/desk.md#compare-the-cost-of-waiting)

## What needs my attention this morning?

A meeting starts at **09:30**. The seller has a **USD 24,500 proposal** on the table. Which terms are still under review, what follow-up is late and which lead needs a response? Try [one connected seller day](docs/workspace.md) with the [fictional exports](examples/workspace) and Python 3.12 or newer.

~~~sh
python -I -B -S gtm.py workspace examples/workspace --at 2026-12-01T08:00:00-06:00 --out ../day
python -I -B -S gtm.py morning ../day --owner S1 --limit 3
python -I -B -S gtm.py context ../day --deal D11
~~~

Expect the 09:30 meeting for D11 and a ranked list starting with D13's late follow-up, lead L11 and D12's overdue close. The context links D11 to account A11 and option OP11. Check D12's contact restriction internally. The brief grants no permission to reach out.

[Bring a folder of exports](docs/workspace.md#bring-your-exports) · [Reuse a mapping across ten tools](docs/workspace.md#review-a-mapping-and-prepare-the-next-cut) · [Trace a record](docs/workspace.md#trace-one-record-across-tools)

## Start with one open pipeline export

After the [D12 date check](#which-deal-is-overdue), try a [different five-row export](examples/ops/open-deals.csv) with missing ownership and duplicate IDs. Use Python 3.12 or newer.

~~~sh
python -I -B -S ops.py triage examples/ops/open-deals.csv --as-of 2026-12-01
~~~

**Four rows need review.** One deal is past its close date. Another has no owner. The same opportunity appears twice, so summing the report would count it twice. Expect `HOLD` and exit 3. Add `--out ../exceptions.csv` to save row numbers, record IDs, owners, suggested review dates and actions in a new private file.

With your own file, start with `python -I -B -S ops.py inspect ../export.xlsx`. The reader recognizes spreadsheet, delimited and JSON layouts. It suggests matching reviews and identifies missing evidence. [Map custom fields and regional formats](docs/operations.md#read-the-plan-once-reuse-it-on-the-next-cut) or [choose a read-only source](docs/operations.md#read-an-approved-source).

| Next question | Workflow |
| --- | --- |
| What cleared, reopened or disappeared? | [Track a review queue](docs/operations.md#carry-work-into-the-next-review) |
| Can another reviewer reproduce this decision? | [Carry evidence across tools](docs/operations.md#carry-one-decision-across-tools) |
| Would a different ranking have put better deals on the calendar? | [Compare historical outcomes at equal capacity](docs/operations.md#would-another-ranking-have-picked-better-opportunities) |

[Review a private folder](docs/bring-your-data.md) · [Pick one of nine starters](STARTER.md) · [Browse offline](#explore-without-a-terminal)

## Which campaign earned the sale?

The webinar receives **$695 more** under last touch. Search loses $645 and partner loses $50. Both reports reconcile to the same $1,385 in applied payments. This fictional example uses the same buyers and invoices throughout.

<picture>
  <source media="(max-width: 660px)" srcset="docs/campaign-credit-small.svg">
  <img src="docs/campaign-credit.svg" width="1100" alt="Fictional campaign comparison. First to last touch shifts $695 to webinar. Search falls from $745 to $100, partner drops from $150 to $100, and $490 stays unattributed. Email has zero under either rule.">
</picture>

Run `python -I -B -S workflows/campaign_cash.py --demo --brief` to see all three models in dollars. Expect `HOLD` (exit 3). A payment or account still needs reconciliation and $490 has no eligible campaign. Moving credit between campaigns cannot establish what caused a sale.

[Compare your own campaign exports](skills/gtm-campaign-attribution/references/attribution.md) or [reconcile payments to invoices](workflows/campaigns.md). For a spend decision, check [cohort maturity](skills/gtm-spend-efficiency/SKILL.md) and compare [contribution against a holdout](skills/gtm-campaign-margin/SKILL.md).

## Start with a $470 decision

Run `python -I -B -S handoff.py --example --brief` from the extracted folder with Python 3.12. Expect `HOLD` (exit 3). Five warnings touch two fictional records in one group. The steward needs to review $470 once. Run `python -I -B -S handoff.py --example` for the [full decision](docs/example-decision.json).

<picture>
  <source media="(max-width: 640px)" srcset="docs/decision-small.svg">
  <img src="docs/decision.svg" width="940" alt="The two possible duplicates carry $250 and $220 of exposure. Count the $470 once across defects.">
</picture>

1. **Look at A4 and A5.** `OR-104` and `or-104` collide after normalization. The two rows disagree on owner coverage and permission. One steward needs to resolve identity before a merge. The quality score does not establish permission to contact either record.
2. **Check the population.** Dropping a row can make this warning disappear. Reconcile the roster independently, including the cutoff, then repeat the check.
3. **Make a decision.** Treat $470 as exposure to review. Keep it out of loss and forecast totals until the steward resolves the records.

[Walk through the repair](docs/operator-guide.md) · [Inspect the source rows](skills/gtm-data-quality/examples/input.json) · [Read the saved result](checks/gtm-data-quality.json)

## Is the account cleanup estimate reliable?

Run `python -I -B -S try_case.py`. After a separate pipeline comparison, it shows why removing one account stops the quality check and how a repair can retain both IDs. For the original eight accounts, `python -I -B -S gtm.py demo data-quality` prints the underlying evidence. Both commands exit 0. The original skill result still says `HOLD`.

| Account roster | All members present | Final row omitted |
| --- | --- | --- |
| Distinct affected accounts | 2 accounts | Unknown |
| Exposed value | $470 | Unknown |
| Review | [HOLD](docs/example-decision.json) | [UNVERIFIED](docs/changed-decision.json) |

To reproduce the omission, [copy the practice folder](docs/bring-your-data.md#set-up-a-separate-folder), remove the last account row and leave `members.csv` intact. Repeat the folder review. Expect `UNVERIFIED` (exit 4). Recover the missing row before quoting exposure.

[Reproduce the change](docs/bring-your-data.md) · [Copy an agent prompt](docs/starter.md) · [See the quality route](docs/routes.md#quality)

## Start with a CRM export

**Before using real records**, read the [output and storage guide](SECURITY.md#what-the-output-can-reveal). A short memo can include IDs and amounts. Aggregate results can reveal individual deals. Keep inputs, logs and outputs in a private workspace outside the repository.

Run `python -I -B -S ops.py inspect ../export.csv --target gtm-data-quality/accounts --plan ../account-map.json` to draft an account mapping. A report may include extra fields, regional amounts or an unfamiliar owner column. The [CSV mapping guide](docs/projection.md) shows how to select fields, declare unit conversions and check coverage before using any of the 105 typed skills.

~~~sh
python -I -B -S workflows/intake.py --skill gtm-data-quality --init ../wide
python -I -B -S workflows/intake.py --skill gtm-data-quality --source ../wide --register ../wide/practice-register.json
~~~

This fictional example has eight accounts, four owners and three segments. The second command checks the column plan and reports three unused columns across the tables. It leaves the files unchanged. Replace the practice register with independent evidence before working with your own data.

## Review a folder of CRM exports

[Account field guide](docs/export-fields.md) · [Agent commands](docs/agent-run.md) · [Map a CSV](docs/projection.md) · [Warehouse SQL](warehouse/README.md)

To [check all six input files](docs/agent-run.md#check-the-packet-before-review), create a fresh fictional packet beside the extracted folder. The [file map](docs/bring-your-data.md#input-map) covers accounts, owners, segments and an independent roster.

~~~sh
python -I -B -S agent.py init ../packet
python -I -B -S agent.py preflight ../packet --actions ../gaps.csv --save ../ready.json
python -I -B -S agent.py run ../packet --expect ../ready.json --save ../decision.json
~~~

Expect `COPIED`, then `READY` (both exit 0), then the [same $470 hold](#start-with-a-470-decision) (exit 3). The receipt binds the review to the checked files. It cannot establish the roster's independence or authorize a merge. For a shorter private summary use `python -I -B -S handoff.py --folder ../packet --brief`.

For paired source and destination exports, [CRM Diff](https://github.com/samuelgtm/crm-diff) checks whether the opportunity still belongs to the correct office.

[Set up your own folder](docs/bring-your-data.md) · [Expected summary](docs/example-decision.json) · [Change one condition](docs/changed-decision.json) · [Command reference](workflow.json)

## Run connected reviews

Skip this setup for standalone examples, including the [benchmark](docs/benchmark.md) and [overnight shift](docs/overnight.md). The full set of connected reviews needs Python 3.12, Node.js 22.18 or newer and nine pinned companion tools. Use a fresh writable parent folder. **This command downloads missing sources from GitHub.**

```sh
python -I -B -S setup_routes.py all
```

Expect `READY` and a suggested example when the pinned sources pass. For an offline inventory, run `python -I -B -S setup_routes.py all --check`. A standalone archive reports `INVALID` (exit 2) and lists missing tools. [Choose just one workflow](docs/routes.md) to install a smaller set. [Upgrade an existing installation](docs/upgrade.md) without replacing your files. The [route diagrams](docs/routes.md#choose-the-decision) show which steps share evidence.

**On `main` only**, the following three guides cover comparisons and decision history.

[Compare two saved reviews](docs/routes.md#compare-two-saved-reviews) to see which tasks changed hands, which holds remain and who reviews the next step.

[Compare retrieval rules and frozen rankings offline](docs/reliability.md) with Forecast Backtest. Inspect the fictional failure ledger and [record a decision](templates/comparison-card.md) before considering automation.

[Reopen a decision history](docs/routes.md#reopen-a-decision-history) to follow a hold through a transfer, closure and reopening. Keep the original packets and receipts with your private index.

## Take a team pack

A migration steward needs the site crosswalk and evidence for a safe cutover. A growth lead needs campaign windows and conversion corrections. [Choose from eight packs](TEAMS.md) for the decision in front of you. Every skill belongs to one pack.

~~~sh
python -I -B -S gtm.py pack
python -I -B -S gtm.py pack migration --to ../crm-review
~~~

The second command copies 11 skills to a new folder. Open its README for the standalone commands. The [offline library](Library.html) filters by team and shows the evidence to collect.

## Take one skill to work

Download the current main branch and extract the full folder. With Python 3.12, run from the repository root. Replace `../skills` with the skills directory used by your agent. The first two commands inspect the requirements and preview the installation. The last one copies only the chosen skill.

```sh
python -I -B -S gtm.py agent lead-response --describe
python -I -B -S gtm.py install lead-response --to ../skills --dry-run
python -I -B -S gtm.py install lead-response --to ../skills
```

**Prefer a ZIP?** Run `python -I -B -S gtm.py install lead-response --zip --to ../bundles` for a single upload-ready folder. Use `--all` in place of the name to build 121 separate ZIPs. Each contains only the listed skill files.

You can also copy [the entire folder](skills/gtm-lead-response) by hand. Keep the folder name, instructions, references, scripts and license together. Reload the client’s skills if needed. [The agent guide](docs/agents.md) covers other runtimes, reply procedures, blank maps and independent rosters.

**Already have an export?** Start with `--headers` to inspect column names. Use `--init` to create empty templates in a new private directory. A missing register still lets you find broken rows. It blocks population claims. [Pick the evidence](docs/materials.md) for a specific decision or use [the export guide](workflows/operate.md) for a multi-step review.

- [Review a migration with your own agenda](workflows/patterns.md). Start with `python -I -B -S workflows/play.py migration --plan` and inspect the file list.
- [Read the warehouse dictionary](warehouse/README.md). Compare grain, keys and currencies before joining any totals. The local models use SQLite.
- [Use the five reply procedures](docs/reply-guides.md). Assign the owner of each unresolved fact before drafting a response.

## Start with your own question

Each playbook groups checks for one decision. Inspect the inputs before combining results. Each executable skill belongs to one of the 29 playbooks. The five reply procedures share one case and have no automatic score.

```sh
python -I -B -S gtm.py find renewal
python -I -B -S gtm.py play migration
python -I -B -S gtm.py play migration --practice
python -I -B -S gtm.py show plan-fit
```

Both migration runs exit 0. Compare `counts`. The first has one `HOLD` and three dependent steps in `WAIT`. The practice inputs send all four steps to `REVIEW`. A person still has to approve any cutover.

## Use a skill in an agent workflow

[Agent setup](docs/agents.md) · [29 playbooks](workflows/README.md) · [8 team packs](TEAMS.md)

Give the agent the [skill instructions](skills/gtm-data-quality/SKILL.md), a permitted local input folder and one decision to prepare. Keep the field mapping and review owner explicit. A useful brief for a migration review is below.

> Compare the account export with the independent roster. List missing references before quoting exposure. Group possible duplicates, count each affected row once and show the owner and source behind each exception. Leave disputed records untouched. Return a private review note with the next check for the data steward.

Use the [machine handoff](workflows/operate.md#machine-handoff) for supported reports. Route on the reported state even when the process exits successfully. Keep permissions to merge, enroll or message outside the reviewer’s job.

## Plan a meeting from the receipts

Five files arrived for five expected reviews. One is a duplicate. Which check went missing?

~~~sh
python -I -B -S review_queue.py --example --slots 3
~~~

The forecast review is absent, so this example exits 4. Three holds stay visible. [Inspect the agenda](docs/agenda.md) to see how to run a meeting with your own list. The queue counts each distinct check once and keeps overlapping dollar amounts separate.

## Explore without a terminal

Download the raw [Workflow Explorer](Explorer.html) file and open it locally. Change a fictional input, see which reviews must wait and save the decision brief. No installation or sign-in is required.

Open [Library.html](Library.html) after extraction to filter all 121 entries by task, area or runtime. [Review.html](Review.html) walks through the three starter decisions. The [workbench](docs/workbench.html) lets you change fictional inputs and trace them across reports. [Handbook.html](Handbook.html) collects the reading material for local search. On GitHub, use the [Markdown directory](CATALOG.md) for rendered links.

[MIT license](LICENSE) for the original code, guides and examples. [Artwork and third-party notices](NOTICE.md). [Safe use](SECURITY.md) · [Report a discrepancy](CONTRIBUTING.md)

[Type and illustration notices](docs/design/README.md)

## Can an upgrade reproduce a saved decision?

From [main source](https://github.com/ai-gtm-co/revenue-skills/archive/refs/heads/main.zip), run `python -I -B -S compatibility.py`. Expect eight role packs, eight team packs and `unknown_decision` set to `REJECTED`. This checks the current source only. Version `0.5.0-rc.2` is a local candidate. The published ZIP is v0.4.0.

[Rehearse rollback and check compatibility](docs/migration.md) across editions only if you have the corresponding bundles and trusted digests. The guide includes measured limits for both CRM export routes.

## Should the planner resume a stopped correction?

**Main only, with Approval Graph and Delivery Recovery source.** [Compare two offline runners](docs/rehearsal.md) on 26 fictional schedules. The planner matched 26 expected outcomes to the script's 23. Correct holds count as matches. Seven attempts remained unresolved and the 35 extra simulated units exceeded the allowance of 12.

## Which record controls a decision?

**Main only, Python 3.12.** Run `python -I -B -S benchmark.py`. Expect one worked example. `ACT` cites the clinic's grant `e-409474` because the later withdrawal belongs to another account. One simulated effect, zero external actions. [Try all 60 fictional development histories](docs/benchmark.md) with one decision and one evidence ID per case. The example produces no score.

## Did the renewal update go through?

**Main only, Python 3.12.** [Run the fictional overnight shift](docs/overnight.md) with a fresh run file. The signed amendment cuts the renewal from 20 seats to 18. After a lost reply, check whether the draft exists before retrying. Expect one simulated USD 9,720 draft and `VERIFIED` at 12 units. Verification checks replay consistency. Buyer contact stays on hold.

## See an exception get resolved

This standalone example works with both v0.4.0 and `main`.

```sh
python -I -B -S replay.py slot-release --stage before --brief
python -I -B -S replay.py slot-release --stage after --brief
```

An expired reservation is still tying up capacity. A release receipt frees the slot and leaves the confirmed booking intact. The first command returns HOLD (3). The second returns REVIEW (0). Neither command contacts a buyer or changes a booking.

[Replay all eight decisions](docs/routes.md#replay-a-single-repair) · [Verify the release and its companion versions](docs/release.md) · [Plan a four-week field review](docs/field-review.md)
