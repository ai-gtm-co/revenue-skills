# Reproduce a discrepancy

Start from a fresh copy of the relevant revision with Python 3.12. For a standalone skill, note its folder name and whether the install came from main or a tagged release. Run `python -I -B -S try_case.py` from its root. Keep the first result, then vary one input in a separate fictional copy. Record the command, changed field, expected decision, actual decision and the evidence that would reverse it. Check both a refusal and its repair. Include the original deadline, currency and scope where relevant.

## Standalone review commands

[The CSV entry](tools/agent_csv.py) and [the specialist entry](tools/agent_files.py) are the source copies of `scripts/agent.py` for their respective modes. Each skill contains a complete copy so the folder works independently. When changing a runner, keep its packaged copies and the reviewed [inventory](checks/materials.json) in sync. Run `python -I -B -S gtm.py check` and try the installed folder from a different working directory. Check missing input, hold, review and roster mismatch where applicable.

Do not upload real records. The maintainer handles changes and releases. Read [safe use and reporting](SECURITY.md) before sharing any reproduction.

## Report a result you cannot explain

Include the release tag or source revision, runtime version, command with placeholder paths, expected state, actual exit code and a minimal fictional reproduction. Describe the decision that would change. Never attach customer exports, private identifiers, actual messages, access details or screenshots of live records. Follow [the security guide](SECURITY.md) for sensitive reports.
