# Compare four weekly reviews

[Rehearse four fictional Fridays](four-fridays.md) with the frozen Weekly Close comparison, private review sheets and a replayable score.

Use this only with an authorized team, a local export and a reviewer who can check source evidence. Keep the comparison sheet private. Run both methods on the same frozen case population, including rows neither method flagged. Before looking at the results, choose the materiality rule, a seed per cut, sample size, reviewer and time measurement. Maintain a private lookup for the opaque case IDs.

1. In week one, save how the current spreadsheet review works and how long it takes. Freeze both sets of flags at the same cutoff. Use the [input layout](../examples/ops/review-candidates.csv). One means the method flagged the case or the case met the materiality rule. Zero means it did not.
2. Give only the generated sheet and approved source evidence to the independent reviewer. It includes all disagreements and material items and samples cases where both methods agree. The person who selected the sample should not disclose either method's flags.
3. The reviewer enters issue, clear or unsure for each ID. Verify the same cut before counting confirmed cases, false alarms, missed issues and unresolved cases. Record review minutes for the same tasks.
4. Repeat for four weeks. Have someone else run the final two closes without editing the input CSV. Record missing evidence, corrections, operator time and exceptions that required another system. Review findings with the team before widening use.

~~~sh
python -I -B -S ops.py pilot ../private/candidates.csv --seed week-1 --sample 10 --out ../private/blind.csv
python -I -B -S ops.py pilot ../private/candidates.csv --seed week-1 --sample 10 --verdicts ../private/blind.csv --minutes 35 29
~~~

Minutes in the command illustrate the argument order, baseline then proposed. Record measured values in an actual review. The sample deliberately emphasizes disagreements. Counts apply only to the reviewed cases. Report the size and selection rule with the result. Keep identities and individual records private.

Check the [weekly reporting basis](https://github.com/ai-gtm-co/weekly-close/blob/main/docs/friday.md#run-the-next-week) before comparing movement. If evaluating a ranking, [capture scores at the cutoff](https://github.com/ai-gtm-co/forecast-backtest/blob/main/docs/capture.md) and wait for the outcome window. A four-week process review alone cannot establish win-rate lift.
