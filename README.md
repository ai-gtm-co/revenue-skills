<h1><picture>
  <source media="(max-width: 600px)" srcset="docs/cover-small.svg">
  <img src="docs/cover.svg" width="1200" alt="Revenue Skills · Find a decision among 116 executable skills, 29 playbooks and five human procedures.">
</picture></h1>

[**Choose your team**](TEAMS.md) &nbsp; · &nbsp; [All 121 skills](CATALOG.md) &nbsp; · &nbsp; [Nine starters](STARTER.md) &nbsp; · &nbsp; [Your data](docs/bring-your-data.md) &nbsp; · &nbsp; [Playbooks](workflows/README.md)

**Two CRM rows have the same external reference. Which owner should keep the account?** Check what the records support before you merge them. The example below shows where the calculation ends and who needs to decide.

These 121 skills cover the work between a marketing signal and a reconciled close. Use one folder on its own, combine checks into a review, or take a procedure to a meeting. The tools run locally without sign-in. They can write local files. They never send messages or write back to a CRM.

## Start with a $470 decision

Extract the whole folder. From its root, run these commands with Python 3.12 and its standard library.

```sh
python -I -B -S try_case.py
python -I -B -S gtm.py demo data-quality
```

The first command reproduces a pipeline change and a separate data-quality investigation. The second prints the evidence behind the quality decision. All the examples are fictional.

<picture>
  <source media="(max-width: 640px)" srcset="docs/decision-small.svg">
  <img src="docs/decision.svg" width="940" alt="The two possible duplicates carry $250 and $220 of exposure. Count the $470 once across defects.">
</picture>

1. **Look at A4 and A5.** `OR-104` and `or-104` collide after normalization. The two rows disagree on owner coverage and permission. One steward needs to resolve identity before a merge. The quality score does not establish permission to contact either record.
2. **Check the population.** Dropping a row can make this warning disappear. Reconcile the roster independently, including the cutoff, then repeat the check.
3. **Make a decision.** Treat $470 as exposure to review. It is neither the value of a lost sale nor a forecast adjustment.

[Walk through the repair](docs/operator-guide.md) · [Inspect the source rows](skills/gtm-data-quality/examples/input.json) · [Read the saved result](checks/gtm-data-quality.json)

## Take a team pack

A migration steward needs the site crosswalk and evidence for a safe cutover. A growth lead needs campaign windows and conversion corrections. [Choose from eight packs](TEAMS.md) for the decision in front of you. Every skill belongs to one pack.

~~~sh
python -I -B -S gtm.py pack
python -I -B -S gtm.py pack migration --to ../crm-review
~~~

The second command copies 11 skills to a new folder. Open its README for the standalone commands. The [offline library](Library.html) filters by team and shows the evidence to collect.

## Start with your own question

| What you need to decide | Playbook | First check |
| --- | --- | --- |
| Can the old CRM be switched off? | `migration` | [Tie the source to the destination](skills/gtm-crm-migration/SKILL.md) |
| Who can take the next inbound lead? | `inbound` | [Inspect ownership and routing](skills/gtm-route-audit/SKILL.md) |
| What changed between two pipeline calls? | `pipeline` | [Separate new deals, movement and missing rows](skills/gtm-pipeline-bridge/SKILL.md) |
| Did we use later information in the forecast? | `vintages` | [Reconstruct the information cutoff](skills/gtm-hindsight-check/SKILL.md) |
| What can the team promise after a correction? | Human review | [Check the plan and keep an opt-out](docs/reply-guides.md) |

Use [the complete directory](CATALOG.md) for every playbook. Each executable skill belongs to one of the 29. The five reply procedures teach a reviewer how to interpret evidence. They share one case and have no automatic score.

```sh
python -I -B -S gtm.py find renewal
python -I -B -S gtm.py play migration
python -I -B -S gtm.py play migration --practice
python -I -B -S gtm.py show plan-fit
```

The first migration run contains exceptions. A dependent step can wait for an earlier finding. The practice run supplies a second set of inputs. Compare `counts` and the individual steps. A successful command means the calculation completed. `HOLD` requires intervention, `WAIT` identifies a dependency and `REVIEW` hands the decision to a person.

## Start with a CRM export

**Before using real records**, read the [output and storage guide](SECURITY.md#what-the-output-can-reveal). A short memo can include IDs and amounts. Aggregate results can reveal individual deals. Keep inputs, logs and outputs in a private workspace outside the repository.

A report may include extra fields, a dollar amount instead of cents, or an owner column with an unfamiliar name. The [CSV mapping guide](docs/projection.md) shows how to select fields, declare unit conversions and check coverage before using any of the 105 typed skills.

~~~sh
python -I -B -S workflows/intake.py --skill gtm-data-quality --init ../wide
python -I -B -S workflows/intake.py --skill gtm-data-quality --source ../wide --register ../wide/practice-register.json
~~~

This fictional example has eight accounts, four owners and three segments. The second command checks the column plan and reports three unused columns across the tables. It leaves the files unchanged. Replace the practice register with independent evidence before working with your own data.

## Review a folder of CRM exports

Five flags affect two rows. Review $470 once. This is the fictional input for the folder command.

~~~sh
python -I -B -S handoff.py --example
~~~

Expect `HOLD` and exit 3. Resolve the highest-exposure identity groups against the steward roster. Count each row once.

[Set up your own folder](docs/bring-your-data.md) · [Expected summary](docs/example-decision.json) · [Change one condition](docs/changed-decision.json) · [Command reference](workflow.json)

## Take one skill to work

[Pick the evidence](docs/materials.md) before mapping a private export. The 105 typed reviews accept a documented JSON shape. The other 11 executable reviews define specialized contracts such as a pair of CSV files and a period. Python runs 114 examples. Two require Node.js 22.13 or newer, including when used in the discovery or capacity playbook.

```sh
python -I -B -S gtm.py check
python -I -B -S gtm.py copy data-quality --to ../quality-review
cd ../quality-review
python -I -B -S scripts/run.py --demo
```

The destination must be new, in an existing parent outside the checkout. The copied folder includes the instructions, example, code and terms for this skill. The recorded result and cross-skill commands stay in the full library. Use [the export guide](workflows/operate.md) to map columns and bring a separately prepared roster. Keep live records out of Git and limit the first comparison to a small, authorized period.

- [Review a migration with your own agenda](workflows/patterns.md). Start with `python -I -B -S workflows/play.py migration --plan` and inspect the file list.
- [Read the warehouse dictionary](warehouse/README.md). Compare grain, keys and currencies before joining any totals. The local models use SQLite.
- [Use the five reply procedures](docs/reply-guides.md). Assign the owner of each unresolved fact before drafting a response.

## Plan a meeting from the receipts

Five files arrived for five expected reviews. One is a duplicate. Which check went missing?

~~~sh
python -I -B -S review_queue.py --example --slots 3
~~~

The forecast review is absent, so this example exits 4. Three holds stay visible. [Inspect the agenda](docs/agenda.md) to see how to run a meeting with your own list. The queue counts each distinct check once and keeps overlapping dollar amounts separate.

## Explore without a terminal

Open [Library.html](Library.html) after extraction to filter all 121 entries by task, area or runtime. [Review.html](Review.html) walks through the three starter decisions. The [workbench](docs/workbench.html) lets you change fictional inputs and trace them across reports. [Handbook.html](Handbook.html) collects the reading material for local search. On GitHub, use the [Markdown directory](CATALOG.md) for rendered links.

Revenue Skills 0.3.0. [MIT license](LICENSE) for the original code, guides and examples. [Artwork and third-party notices](NOTICE.md). [Safe use](SECURITY.md) · [Report a discrepancy](CONTRIBUTING.md)

[Type and illustration notices](docs/design/README.md)
