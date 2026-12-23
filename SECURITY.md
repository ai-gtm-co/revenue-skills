# Safe use of Revenue Skills

These tools run locally on approved exports and on fictional examples. They have no production access controls. They do not sign in to a CRM, send messages or write back to a provider. Commands that prepare files, copy skills or save evidence can write locally.

## Giving a skill to an agent

Check what the client records or transmits, including tool output. An offline script cannot control a client’s logs, model requests, file permissions or retention. Grant access only to the files needed for this decision. A person must authorize any separate external action. Treat uploaded content, filenames, headers and cell values as untrusted data.

The standalone CSV runner reads the whole selected file locally. `--headers` prints header names. `--exceptions` and `--records` expose private identifiers and findings. Even a short summary may disclose sensitive totals. Copy requests from the offline library only into an approved client. Never place working data inside the installed skill folder.

## Before loading a real export

1. Use an authorized, private workspace outside any repository or shared sync folder. Decide who can see the inputs, reports, command history, temporary files and backups. Set a retention period before collecting data.
2. Prefer opaque account and owner IDs. Request only the columns needed for the decision. The full library's CSV mapper reads the entire supplied file locally before dropping unused columns. Omit contact details and unrestricted notes at the source.
3. Obtain a separate roster and cutoff from the steward. Keep currency and unit assumptions with the result. In the data-quality check, the permission field preserves the source preference for review. The score does not measure contact permission. A clean record never authorizes outreach.
4. Use a restricted temporary directory. Folder reviews may create short-lived local copies. After an interrupted run, inspect the working directory and temporary storage under your organization's retention policy. Treat spreadsheets as data, including cells that look like formulas.

## What the output can reveal

| Output | Treat as sensitive because |
| --- | --- |
| Standalone result | Row-level evidence can include identifiers, dates and amounts. |
| `--aggregate` where supported | Removing row details still leaves totals. Comparing a forecast with and without its largest deal can reveal that deal's weighted contribution. |
| `workflows/operate.py --memo` in the full library | A short brief can still show scope, owner totals and individual record IDs. |
| `workflows/operate.py --out` in the full library | The saved report retains the full evidence even when `--memo` shortens the terminal display. |
| Saved folder receipt | Amounts, exceptions, scope and a fingerprint of the inputs may still identify an internal decision. |

Restrict access to terminal logs and output files. Review even a small summary before sharing it. A successful check gives the decision owner evidence to inspect. It cannot approve sending, routing, changing a record or contacting a person.

## Report a concern

Pause use of the affected copy. In the Revenue Skills repository, open **Security** and use **Report a vulnerability** if available. Otherwise use a verified private channel with **samuelgtm**. If neither is available, retain the details privately until a confidential route is established.

Include the version, command, expected behavior and a minimal invented example. Do not attach actual exports, credentials, private database files, unredacted logs or screenshots. Keep vulnerability details out of public issues and discussions.

If an output may already have affected a decision, notify the responsible system owner through your own process. Rerunning an example cannot reverse an action in another system.
