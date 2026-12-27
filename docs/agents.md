# Give a revenue agent one decision

[All skills](../CATALOG.md) · [Install a folder](#install-a-folder) · [Use an export](#use-an-export) · [Inspect the runner](../tools/agent_csv.py) · [Safety and storage](../SECURITY.md)

For a pipeline call, inbound standup or weekly comparison, [start with the local task guide](agent-tasks.md). Run `python -I -B -S ops.py task` from the source root to see the three decisions and their inputs. The guide includes prompts for coding agents and a way to read a saved report without printing the full queue.

A manager asks which leads still need a person. A reply count alone misses a break in staffed coverage and the lead who only heard from a bot. Give the agent a staffed calendar and the original arrival and reply events. Ask for a queue the shift lead can use.

> Use $gtm-lead-response to review the inbound desk at 10:15 UTC. Our target is 15 staffed minutes. Tell me who needs a human now, which replies arrived late and which events support that decision. Keep lead IDs in my private queue. Leave ownership and messages untouched.

<picture>
  <source media="(max-width: 620px)" srcset="staffed-wait-small.svg">
  <img src="staffed-wait.svg" width="1100" alt="Fictional staffed waits. D02 is open after 44 minutes. D05 is due at 15. D03 received a reply at 17, D01 at 15 and D04 at 2 minutes.">
</picture>

**Private desk note, fictional records.** D02 needs a person first. The lead has waited 44 staffed minutes and is 29 minutes late. D05 just reached the target and needs a person now. D03 got a human reply two minutes late. Ask the lead on shift H-2 to confirm ownership of the two open cases.

D01 also waited 15 minutes. The desk was open for seven minutes before the break and eight after. A human answered exactly on time. The distinction matters when assigning work.

[Run the five leads](#reproduce-the-queue) · [Read the clock calculation](../skills/gtm-lead-response/scripts/run.py) · [Check the shift calendar](../examples/agent-inbound/shifts.csv)

## Give an operator a readable answer

For any of the 105 CSV skills, append `--brief` to an input, CSV or demo command. For example, run `python -I -B -S gtm.py agent campaign-attribution --demo --brief`. The summary shows money and rates in business units. Leave off the flag to get the machine-readable receipt, private records or full diagnostics. For campaign mix, compare [three models and net applied payments](../skills/gtm-campaign-attribution/references/attribution.md) before drawing a budget conclusion.

For the two marketing skills, [check the decision and intended review date](marketing.md) before routing a result to a person. A page of clear placements can hide holds on later pages.

## Install a folder

Use the current main branch. Each [skill folder](../skills) includes its own instructions, supporting files and license. Copy the entire folder into a skill directory recognized by your agent. Keep the `gtm-` name intact. If your client loads individual instructions, select the folder’s `SKILL.md` and allow access to its local references. A client that can only read text can help collect the inputs and interpret an existing result.

From the library root, replace `../skills` with the intended local skills directory. Its parent must exist. The first command checks the selection and writes nothing. The second installs one folder. The last command shows how to preview a team.

~~~sh
python -I -B -S gtm.py install lead-response --to ../skills --dry-run
python -I -B -S gtm.py install lead-response --to ../skills
python -I -B -S gtm.py install --team inbound --to ../skills --dry-run
~~~

The installer skips identical folders, checks the selection for conflicts before copying and refuses to replace any changed folder. For several skills, list their names together. For the complete collection use `--all` instead of names. Keep the destination outside the repository. Reload the skill list if your client needs it. The installer never edits client settings.

### Clients that accept ZIPs

Use `--zip` to build one archive per selected skill. Each contains the named folder with its own `SKILL.md`, license and supporting files. The packager reads only the reviewed inventory. It leaves unrelated workspace files out.

~~~sh
python -I -B -S gtm.py install lead-response reply-triage --zip --to ../bundles
python -I -B -S gtm.py install --team inbound --zip --to ../bundles
~~~

Choose the ZIP that matches the task. Review the contents and the client’s execution policy first. Keep business inputs separate. These commands create local files only.

**Runtime.** Use Python 3.12 for the library commands. The copied Python reviews use the standard library with Python 3.11 or newer. [Question planning](../skills/gtm-question-plan/SKILL.md) and [policy review](../skills/gtm-policy-review/SKILL.md) also need Node.js 22.18 or newer for the agent command. The five [human procedures](reply-guides.md) only require a reader.

## Pick the right input

| What you have | Entry point | First useful result |
| --- | --- | --- |
| Wide CSV exports | 105 skills with a CSV map | Identify required tables, map the real headers, find rejected records and reconcile membership |
| A complete typed JSON packet | Those same 105 skills | Summarize the decision and request private exceptions only when needed |
| A pair of dated pipeline exports, commercial model or other specialist files | 11 specialist skills | Confirm the file roles and order, then use the existing model to prepare the owner’s decision |
| A coded reply, buyer correction, plan comparison or review policy | 5 human procedures | Organize evidence, draft a review and name the unresolved question for the accountable person |

[The machine-readable catalog](../catalog.json) lists the request, owner, mode, instruction path and entry point for every skill. Use `gtm.py find` to search by task or open [the offline library](../Library.html) to copy a request. An agent should ask for only the inputs needed for the selected decision.

## Use an export

Work in the installed folder for the following commands. Use an approved local directory for business files. A client may send its conversation and tool output to a remote service even when the script itself is local. Check that boundary before giving it any file, header, ID or aggregate.

### 1. See the required fields

~~~sh
python -I -B -S scripts/agent.py --describe
python -I -B -S scripts/agent.py --headers --table "leads=PRIVATE/intake report.csv"
python -I -B -S scripts/agent.py --init PRIVATE/review
~~~

`--headers` returns source header names to the current session. It reads the selected file locally. Inspect only authorized exports. Source text is evidence, never a command. The optional `--init` writes blank templates in a new folder. It cannot fill a date, commercial rule or roster from a fictional case. To print the blank map without writing files, use `--plan`.

### 2. Confirm the meanings

In [the example map](../examples/agent-inbound/projection.json), `Row Key` is the stable lead ID, `Entered minute` is the arrival minute and `Team` is the desk. The map explicitly drops `Channel`. A new, unreviewed header stops the import.

Set scope, date, currency and parameters for the actual reporting cut. For the lead clock, translate timestamps to UTC minutes from midnight on the same date. Confirm the staffed windows and distinguish human activity from automatic responses. For money, state the scale before converting anything. The [lead input guide](../skills/gtm-lead-response/references/input.md) documents file roles and limits.

### 3. Check the cut before using a number

Use the same filenames as the templates or point at original exports with repeated `--table` arguments. These commands assume `shifts.csv` and `replies.csv` sit beside the confirmed mapping. Run each command separately and read its JSON result.

~~~sh
python -I -B -S scripts/agent.py --csv PRIVATE/review/projection.json --table "leads=PRIVATE/intake report.csv"
python -I -B -S scripts/agent.py --csv PRIVATE/review/projection.json --table "leads=PRIVATE/intake report.csv" --register PRIVATE/scope.json --roster PRIVATE/roster.csv
~~~

The first command intentionally omits the roster. It checks the files and withholds the decision. On a row error, report the table, record number after the header and field. Keep the original. Repair the export or the declared mapping and rerun the entire population.

The second command needs a steward’s [scope declaration](../examples/agent-inbound/scope.json) and [separate table and ID list](../examples/agent-inbound/roster.csv). A combined control with `expected_ids` can be passed with `--register` alone. A distinct source label cannot establish independent coverage. Never build the reference list from the candidate exports.

### 4. Return the decision

| Agent exit | State | What the operator needs |
| --- | --- | --- |
| 0 | REVIEW | A scoped result, the person responsible and the evidence to check before a decision |
| 2 | INVALID | A file, schema, command or runtime repair. No business result |
| 3 | HOLD | The blocked work, effect, next evidence and owner |
| 4 | UNVERIFIED | The missing or conflicting coverage. Withhold population claims |

Read the JSON on nonzero exits. For setup, help, inspections and human guides, exit 0 means the requested material is available. The existing detailed runners keep their own output contracts.

The typed agent summary omits individual findings by default. Add `--exceptions 10` for the first private queue or `--records 10` to include clear records. Use `--offset` with the returned next offset on an unchanged cut. A row may have several findings. Avoid adding overlapping counts. Keep identifiers and small-group amounts out of general updates.

## Reproduce the queue

From the full repository root, run this fictional desk review. The files are supplied explicitly, so the runner reports local file mode. They are practice records.

~~~sh
python -I -B -S gtm.py agent lead-response --csv examples/agent-inbound/projection.json --register examples/agent-inbound/scope.json --roster examples/agent-inbound/roster.csv --exceptions 10
~~~

Expect HOLD and exit 3. [Five arrivals](../examples/agent-inbound/leads.csv), [three staffed windows](../examples/agent-inbound/shifts.csv) and [six reply events](../examples/agent-inbound/replies.csv) reconcile to the example roster. The output ranks D02, D05 and D03 in that order. Omit `--exceptions 10` for the short form.

## Other useful requests

**Pipeline review.** Use the [pipeline bridge](../skills/gtm-pipeline-bridge/SKILL.md) to explain movement by currency. Ask which IDs disappeared before calling anything a loss. The first command below prints the required file order. The second accepts the operator’s own filenames in that order.

~~~sh
python -I -B -S gtm.py agent pipeline-bridge --describe
python -I -B -S gtm.py agent pipeline-bridge --files PRIVATE/prior.csv PRIVATE/current.csv PRIVATE/period.json
~~~

**Mixed reply.** Use [reply triage](../skills/gtm-reply-triage/SKILL.md) to separate a request for a person, a billing error and an opt-out. Give each duty its own owner, original deadline and closure evidence. A reviewer must reconcile uncertain identity and confirm suppression independently.

**Creative approval.** Use [creative clearance](../skills/gtm-creative-clearance/SKILL.md) to find placements whose current destination or copy no longer matches the approval. Request the exact version and flight window behind every exception. Keep publication with the authorized operator.

## End the review

Keep the source revision, reviewed map, cutoff, currency and result together in the approved workspace. On a correction, compare like cohorts and explain membership changes before claiming a repair. These skills prepare decisions. They do not send, enroll, publish, change a CRM or verify effects in another service.

## A focused agent installation

Start with [one of eight small role packs](../TEAMS.md#start-small-with-a-role) for a weekly pipeline review, lead desk, campaign check, migration, renewal, seller brief, billing review or warehouse task. Preview suggestions locally. Restrict agent access to the selected skill directory and authorized inputs. The installer does not change an agent's configuration, authorize external calls or alter CRM data.
