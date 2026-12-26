# Should the queue change its dispatch rule?

In this fictional example, simultaneous matching gives the only available T2 worker to L2 at arrival. L1 starts with W2 instead. L3 then waits 16 more minutes. The manager can weigh that displacement against one fewer deadline breach and nine fewer total minutes waiting. A shorter W2 shift removes the case for recommending a change.

## Reproduce the comparison

Run from a trusted parent containing the three checkouts below, with Python 3.12. These commands use temporary private storage. They do not change an existing route, release or lock. For a flat installation set the three repository paths to sibling folders under the same parent.

~~~powershell
$w = 'ai-gtm-co/weekly-close'
$l = 'samuelgtm/lead-routing'
$h = 'ai-gtm-co/revenue-skills'
$out = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString()))
python -I -B -S "$w/process_events.py" --source "$w/cases/inbound.json" --save "$out/events.json"
foreach ($name in 'stable','unstable') {
    $staff = "$l/examples/$name.json"
    python -I -B -S "$l/simulate.py" --events "$out/events.json" --staffing $staff --save "$out/$name.json"
    python -I -B -S "$h/diagnose.py" --events "$out/events.json" --staffing $staff --run "$out/$name.json" --tools-dir . --save "$out/$name-report.json"
}
python -I -B -S "$h/checks/check_inbound.py" --tools-dir .
~~~

[The diagnostic](../diagnose.py) runs the two producer CLIs from the selected tools directory with isolated Python in a temporary folder. Select a trusted checkout tree. Keep the files small and local. The program compares both reconstructed JSON artifacts, including scope, evidence, demand, assignments, windows and outcomes, before writing a fresh report outside Git. Changed inputs, duplicate properties, replay differences or invalid data exit 2 without a new report. The evidence digest supports comparisons across runs. It cannot prove provenance, current permissions or completeness of the original source.

## Read the report

The observed history and the two simulations answer different questions. Under `observed`, five leads go from arrival through service to completion. L4 has two transfers and a hold. Repeated steps flag possible rework. They do not prove a step was unnecessary. Two of the three observed late completions end in Q1 and one in Q3. Event E3 arrived late in the log. Follow its ID in the export to see one shared meeting. A late recording and an SLA breach are separate observations.

Under `comparisons.base`, read each policy's simulated wait from original arrival to service start, including fixed blocks. Percentiles use nearest rank. Unfinished waits stop at the horizon. Unknown arrivals are omitted from wait statistics and retained as exceptions. Completion exactly on the deadline is on time.

| Full shifts | Available minutes | Total wait | p50 | p95 | Maximum | Breaches | Unfinished |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Earliest deadline | 495 | 65 | 0 | 35 | 35 | 1 | 0 |
| Matching | 495 | 56 | 0 | 30 | 30 | 0 | 0 |

Each row in `displaced_work` shows worker, start, end and serving queue before and after. Positive wait deltas identify displaced work. Look up exceptions by lead, then use the original queue, evidence IDs and the run's UTC minute windows to examine the wait. Reason counts may overlap. Queue counts use one original queue per exception.

## Decide whether to seek review

* **RECOMMEND_REVIEW** exits 0. In the full-shift example, matching reduces breaches and total waiting in all five comparisons, with no unfinished work or increase in p95 or maximum wait. The doubled burst still has three breaches, down from four. Removing W3 leaves 345 staff minutes for each policy.
* **WITHHOLD** exits 3 with no recommendation. W2's short shift lasts exactly 20 minutes. Extending each job by one minute means W2 can no longer take L1. Both rules now produce two breaches. The doubled burst also ties. A missing observation or unfinished job independently blocks advice.

Hold or revert to earliest deadline if any comparison loses the improvement, tail wait rises or cases remain incomplete. Revalidate after evidence, staffing, permission or policy changes. The model assumes continuous service, fixed prerequisites and known durations. Matching optimizes one instant at a time. The [integration check](../checks/check_inbound.py) verifies access and minutes across both plans and refuses altered evidence. These are synthetic comparisons for human review. No job is assigned outside the simulation.
