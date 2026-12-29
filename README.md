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

These examples require the current `main` source tree. The first three reviews need only Python 3.12 and Revenue Skills.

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

**Try a decision with fictional data.** Have only Revenue Skills? Run `python -I -B -S doctor.py attendance` to see what an extra USD 10 in an empty month does to the cost per attendee. For all three comparisons, [set up the pinned source ZIPs](docs/first-run.md) and run this offline from Revenue Skills.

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

**121 standalone skills.** Give an agent a complete folder and one decision to prepare. Of the 116 executable reviews, 105 can read your CSV exports and 11 use specialist inputs. Five more guide a human review. No account required. The tools can write local files. They never send a message or update a CRM.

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

Open `../notices/renewals.csv`. One notice date has passed, another falls within 30 days and a third account needs the signed terms. The last case keeps the review `UNVERIFIED` (exit 4).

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

The brief keeps meetings on the calendar and ranks the remaining work. Open the account context to trace the meeting back to the contact, opportunity and Deal Desk option. A second seller sees a different agenda.

[Bring a folder of exports](docs/workspace.md#bring-your-exports) · [Reuse a mapping across ten tools](docs/workspace.md#review-a-mapping-and-prepare-the-next-cut) · [Trace a record](docs/workspace.md#trace-one-record-across-tools)

## Start with one open pipeline export

A forecast call starts in ten minutes. Which opportunities need an owner, a new close date or a check for duplicate rows? Try the [five-row example](examples/ops/open-deals.csv) using Python 3.12 or newer.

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

Run `python -I -B -S handoff.py --example --brief` for a short decision with the example files. Add `--brief` to your `--folder` command for the same view of a private export. The saved JSON keeps the exact values for reconciliation.

## Which campaign earned the sale?

The webinar receives **$695 more** under last touch. Search loses $645 and partner loses $50. Both reports reconcile to the same $1,385 in applied payments. This fictional example uses the same buyers and invoices throughout.

<picture>
  <source media="(max-width: 660px)" srcset="docs/campaign-credit-small.svg">
  <img src="docs/campaign-credit.svg" width="1100" alt="Fictional campaign comparison. First to last touch shifts $695 to webinar. Search falls from $745 to $100, partner drops from $150 to $100, and $490 stays unattributed. Email has zero under either rule.">
</picture>

Run `python -I -B -S workflows/campaign_cash.py --demo --brief` to see all three models in dollars. [Compare your own campaign exports](skills/gtm-campaign-attribution/references/attribution.md) or [reconcile payments to invoices](workflows/campaigns.md). For a spend decision, check [cohort maturity](skills/gtm-spend-efficiency/SKILL.md) and compare [contribution against a holdout](skills/gtm-campaign-margin/SKILL.md).

## Start with a $470 decision

Two fictional CRM rows share an external reference. Five warnings touch two records. The steward needs to review $470 once.

<picture>
  <source media="(max-width: 640px)" srcset="docs/decision-small.svg">
  <img src="docs/decision.svg" width="940" alt="The two possible duplicates carry $250 and $220 of exposure. Count the $470 once across defects.">
</picture>

1. **Look at A4 and A5.** `OR-104` and `or-104` collide after normalization. The two rows disagree on owner coverage and permission. One steward needs to resolve identity before a merge. The quality score does not establish permission to contact either record.
2. **Check the population.** Dropping a row can make this warning disappear. Reconcile the roster independently, including the cutoff, then repeat the check.
3. **Make a decision.** Treat $470 as exposure to review. Keep it out of loss and forecast totals until the steward resolves the records.

[Walk through the repair](docs/operator-guide.md) · [Inspect the source rows](skills/gtm-data-quality/examples/input.json) · [Read the saved result](checks/gtm-data-quality.json)

Extract the whole folder. From its root, run these commands with Python 3.12 and its standard library.

```sh
python -I -B -S try_case.py
python -I -B -S gtm.py demo data-quality
```

The first command reproduces a pipeline change and a separate data-quality investigation. The second prints the evidence behind the quality decision. All the examples are fictional.

Before reviewing a fresh account export, [check all six input files](docs/agent-run.md#check-the-packet-before-review). Save the receipt and pass it to the review to catch files that changed between extraction and sign-off.

~~~sh
python -I -B -S agent.py preflight ../packet --actions ../gaps.csv --save ../ready.json
python -I -B -S agent.py run ../packet --expect ../ready.json --save ../decision.json
~~~

## Is the account cleanup estimate reliable?

Fictional replay with one change to the input.

| Account roster | All members present | Final row omitted |
| --- | --- | --- |
| Distinct affected accounts | 2 accounts | Unknown |
| Exposed value | $470 | Unknown |
| Review | [HOLD](docs/example-decision.json) | [UNVERIFIED](docs/changed-decision.json) |

Five issue flags affect two accounts. Count exposure once per account. If the independent register still lists a missing member, recover that row before quoting exposure.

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

Start with the [file map](docs/bring-your-data.md#input-map) for accounts, owners, segments and an independent roster. The following command uses the bundled fictional population.

~~~sh
python -I -B -S handoff.py --example
~~~

Expect `HOLD` and exit 3. Resolve the highest-exposure identity groups against the steward roster. Count each row once.

Read `total_issue_flags` beside `distinct_affected`. Count each affected row once in `exposed_minor`. Reconcile the roster before anyone chooses a surviving record.

For paired source and destination exports, [CRM Diff](https://github.com/samuelgtm/crm-diff) checks whether the opportunity still belongs to the correct office.

[Set up your own folder](docs/bring-your-data.md) · [Expected summary](docs/example-decision.json) · [Change one condition](docs/changed-decision.json) · [Command reference](workflow.json)

## Run connected reviews

For a single decision, the skills in this checkout work on their own. For cross-tool reviews, run this once from Revenue Skills.

```sh
python -I -B -S setup_routes.py all
```

Setup checks Python and Node.js and downloads nine pinned tools into sibling folders. [Choose just one workflow](docs/routes.md) to install a smaller set. [Upgrade an existing installation](docs/upgrade.md) without replacing your files. The [route diagrams](docs/routes.md#choose-the-decision) show which steps share evidence.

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

The first migration run contains exceptions. A dependent step can wait for an earlier finding. The practice run supplies a second set of inputs. Compare `counts` and the individual steps. A successful command means the calculation completed. `HOLD` requires intervention, `WAIT` identifies a dependency and `REVIEW` hands the decision to a person.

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

**Available on `main` only.** The upgrade guide, planner rehearsal, decision benchmark and overnight shift require current source. The published ZIP is v0.4.0. Version `0.5.0-rc.2` is a local candidate.

[Rehearse rollback and check compatibility](docs/migration.md) with the published release, a local candidate and current source. The guide includes measured limits for both CRM export routes.

## Should the planner resume a stopped correction?

[Compare two offline runners](docs/rehearsal.md) on 26 fictional schedules. The planner recovered three additional cases and exceeded the example cost allowance. Inspect the holds and replay every tool call.

## Which record controls a decision?

Run `python -I -B -S benchmark.py` to see why a later withdrawal from another account leaves a clinic's permission intact. [Try the 60 fictional development histories](docs/benchmark.md) with one decision and one evidence ID per case. Every effect is simulated locally.

## Did the renewal update go through?

[Run a fictional overnight shift](docs/overnight.md) with a 12-unit budget. Read a late seat correction, calculate the revised renewal and recover a lost reply without posting twice. The offline simulator records each paid operation for replay.

## See an exception get resolved

```sh
python -I -B -S replay.py slot-release --stage before --brief
python -I -B -S replay.py slot-release --stage after --brief
```

An expired reservation is still tying up capacity. A release receipt frees the slot and leaves the confirmed booking intact. The first command returns HOLD (3). The second returns REVIEW (0). Neither command contacts a buyer or changes a booking.

[Replay all eight decisions](docs/routes.md#replay-a-single-repair) · [Verify the release and its companion versions](docs/release.md) · [Plan a four-week field review](docs/field-review.md)
