# Verify a revenue review before adoption

Start with fictional exports. The local replay compares results against independently summed rows, permutes columns and records, withholds currency and tests the private owner view. Run from the source root using Python 3.12.

~~~sh
python -I -B -S checks/check_operator_replay.py
python -I -B -S checks/check_recurring.py
python -I -B -S checks/check_operator_tasks.py
~~~

The first check covers open balances by currency, unexplained exits, deal dates, retained restrictions and identifier isolation. The second challenges day-to-day changes and stale inputs. The third exercises aggregate and private output contracts. The checks return 0 when their assertions pass, including expected business holds.

## Evaluate a new workflow

1. Have a steward prepare two fresh synthetic cuts and separately calculate the answer from the source rows. Include closed and zero-value deals, an absent ID, a transfer, a restriction and a field unavailable for one check. Keep the answers separate.
2. Give independent reviewers the same decision and starting files. Have one use their normal process. Give another the [agent guide](agent-tasks.md). Record the exact edition and client, available runtime, attempts, recovery steps and any extra code. Avoid sharing corrections between sessions.
3. Compare final answers by source key and currency. Distinguish absent rows from confirmed exits, stage selection from movement and owner labels from permission. Inspect each owner file for other recipients' data. Recheck the complete private queue before using a short page.
4. Repeat with a fresh export. Reorder the columns. Then rename a required field and confirm a saved map stops for review. Keep previous results intact.
5. Reject any result with leaked records, unsupported authority, a lost restriction, unexplained financial differences or a silent change of coverage. Preserve failures alongside successful trials in restricted storage. Investigate changes before adopting the workflow.

Review times require comparable operators and an observed clock. Script runtime and command count alone cannot establish time saved. For an actual close, request [source controls](intake.md). A successful replay establishes behavior on the given examples only.
