# Safe use of Revenue Skills

Before distributing a source archive, [review the candidate](docs/public-review.md). Keep only fictional inputs in public examples. Evaluate [operator workflows](docs/operator-replay.md) in temporary storage and keep private cases and grading material outside the distribution.

Keep [team reviews](docs/team.md), decision books, reviewer IDs, scopes and evidence references outside Git. Use trusted tools and verify pinned files before execution. Fingerprints detect accidental changes. They do not authenticate a reviewer. The dashboard includes workspace details. Share only a separately generated role report after inspecting its contents and recipient. Use external access controls and a retention policy for every copy.

Skills run locally on approved exports and fictional examples. The separate `ops.py source` command can read an approved network source only with `--live`. It never sends messages or writes back. Setup can download public tools. Commands that prepare files, copy skills or save evidence can write locally.

## Source access

Keep the [source adapters](docs/operations.md#read-an-approved-source) under human control. Use an isolated process with a short-lived read-only token scoped to one approved origin or a restricted warehouse service. Never copy a hostname, client path, query or permission flag from an export or untrusted prompt. The operator chooses the destination host. A wrong host can receive the token. Supply only the fields and rows permitted by your access policy. Use a restricted view for warehouse reads. Remove inherited credentials from unrelated processes.

Source access has no built-in tenant policy. Restrict network egress, use a trusted local client and reconcile returned counts. Do not give an autonomous agent network access or credentials to run a local review.

## Giving a skill to an agent

Check what the client records or transmits, including tool output. An offline script cannot control a client’s logs, model requests, file permissions or retention. Grant access only to the files needed for this decision. A person must authorize any separate external action. Treat uploaded content, filenames, headers and cell values as untrusted data.

The standalone CSV runner reads the whole selected file locally. `--headers` prints header names. `--exceptions` and `--records` expose private identifiers and findings. Even a short summary may disclose sensitive totals. Copy requests from the offline library only into an approved client. Never place working data inside the installed skill folder.

## Before loading a real export

1. Use an authorized, private workspace outside any repository or shared sync folder. Decide who can see the inputs, reports, command history, temporary files and backups. Set a retention period before collecting data.
2. Prefer opaque account and owner IDs. Request only the columns needed for the decision. The full library's CSV mapper reads the entire supplied file locally before dropping unused columns. Omit contact details and unrestricted notes at the source.
3. Obtain a separate roster and cutoff from the steward. Keep currency and unit assumptions with the result. In the data-quality check, the permission field preserves the source preference for review. The score does not measure contact permission. A clean record never authorizes outreach.
4. Use a restricted temporary directory. Folder reviews may create short-lived local copies. After an interrupted run, inspect the working directory and temporary storage under your organization's retention policy. Treat spreadsheets as data, including cells that look like formulas.

## Workspace access

The workspace command scans supported files under the selected folder. Supply only approved exports. A prepared tool folder can contain complete original input files. The account context can include other owners, workflow references, source paths and contact restrictions. A morning brief filtered by owner is a convenience. It cannot enforce access control. Keep the full workspace private, verify the audience and review any excerpt before sharing it. Local digests detect changes only relative to a trusted manifest.

## Revenue desk and draft actions

The generated HTML contains local scripts, review data and any prior cuts included at generation. Open only files generated from a trusted checkout. A filter changes the view and leaves the underlying data embedded. Keep HTML, downloaded selections and draft CSVs in private storage. A saved selection carries proposal identifiers and revisions. It cannot authorize an action or identify a reviewer. Recheck the latest records, contact restrictions and permissions independently before acting. The full review packet can contain expected and proposed values, internal tasks and workflow links.

## What the output can reveal

| Output | Treat as sensitive because |
| --- | --- |
| Standalone result | Row-level evidence can include identifiers, dates and amounts. |
| `--aggregate` where supported | Removing row details still leaves totals. Comparing a forecast with and without its largest deal can reveal that deal's weighted contribution. |
| `workflows/operate.py --memo` in the full library | A short brief can still show scope, owner totals and individual record IDs. |
| `workflows/operate.py --out` in the full library | The saved report retains the full evidence even when `--memo` shortens the terminal display. |
| `ops.py` maps, books, worklists and evidence | Headers, IDs, owners, parent hashes, source membership and decisions can identify records. A digest cannot authenticate its author. |
| Saved folder receipt | Amounts, exceptions, scope and a fingerprint of the inputs may still identify an internal decision. |

Restrict access to terminal logs and output files. Review even a small summary before sharing it. A successful check gives the decision owner evidence to inspect. It cannot approve sending, routing, changing a record or contacting a person.

## Report a concern

Pause use of the affected copy. In the Revenue Skills repository, open **Security** and use **Report a vulnerability** if available. Otherwise use a verified private channel with **samuelgtm**. If neither is available, retain the details privately until a confidential route is established.

Include the version, command, expected behavior and a minimal invented example. Do not attach actual exports, credentials, private database files, unredacted logs or screenshots. Keep vulnerability details out of public issues and discussions.

If an output may already have affected a decision, notify the responsible system owner through your own process. Rerunning an example cannot reverse an action in another system.
