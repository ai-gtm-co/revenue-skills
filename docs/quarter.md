# Take over a fictional quarter

**Operator usability unverified. Human times unmeasured.** All records are fictional. The replay runs locally with no model, external action, approval or send authority. A matching replay verifies this example only. It cannot establish live permissions, complete records or commercial performance.

## Install and check

Use Python 3.12 and Node.js 22.18 on PATH. No package installation, Git, server, account or connection is needed for the ZIP. Use trusted executables and an empty temporary folder. Check the ZIP SHA-256 against the builder's separately retained value before extraction. A digest inside an untrusted package cannot authenticate it.

In PowerShell set `$zip` to the local file and `$expected` to that digest. Run the following in the same shell.

~~~powershell
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) { throw 'Wrong archive' }
$dir = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
Expand-Archive -LiteralPath $zip -DestinationPath $dir
Set-Location $dir
$q = 'ai-gtm-co/revenue-skills/quarter.py'
python -I -B -S $q
~~~

Each command verifies the [manifest](../examples/quarter/manifest.json) and stages only the specified files in temporary storage. It recomputes every week, checks states, assignments, evidence hashes and the final comparison, then prints the requested output. Exit 0 includes intentional holds. Exit 2 means stop and check the edition, files and prerequisites. Restore a known copy and repeat in a new folder. Keep the ZIP and digest together with saved results.

## First answer and operator takeover

~~~powershell
$six = python -I -B -S $q --week 6 --role evidence | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Week six replay failed' }
$seven = python -I -B -S $q --week 7 --role evidence | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Week seven replay failed' }
if (!$six.summary.evidence_sha256 -or $six.summary.evidence_sha256 -cne $seven.previous_sha256) {
    throw 'Stop and verify the handoff'
}
$six.summary.evidence_sha256
$six.views.manager.work
$seven.views.manager.oldest
python -I -B -S $q --week 7 --role seller --seller seller-a
python -I -B -S $q --week 7 --role seller --seller seller-b
python -I -B -S $q --week 7 --role controller
python -I -B -S $q --week 8 --role evidence
~~~

1. Operator 2 takes the week-six task list and digest from operator 1. Match the week-six digest to `previous_sha256` in week-seven evidence. Verify that `R-17/missing-page` kept its original source `W04/R-17/missing-page/page-2`. The controller owns this 21-day hold. Commercial ownership stays with seller-a.
2. Locate W04 in the [register](../examples/quarter/register.json). Page 1 contains R-09. Page 2 is absent. The controller sees a missing USD price against 12,000 expected cents per seat. Keep EUR separate. Never substitute zero. Each seller sees only their own rows, tasks and oldest source. Export only the selected seller JSON. The role selector is a projection, with no authentication. Manager, controller, evidence, full JSON and the package itself are multi-owner.
3. For resolution, compare `recovered_pages` with W04–W07 controls in the original migrated order. At W08 each restored R-17 page has 12,000 cents. Close only the page task. Verify that the new signed quote separately reconciles to 11,000 cents and that the notice and pricing holds remain. The oldest source becomes `W08/R-17/notice`. In week-eight evidence inspect `approval_graph.events[0].requests[0].citation`, line 6 of notice-17. Obtain the signed disposition before accepting email as a notice channel. No request is sent.

## Trace each decision

Use `--week N --role evidence` to inspect a cut, `--json` for the entire audit or `--comparison` for the late correction. Each SHA-256 covers the snapshot without its summary, including the previous digest, using sorted compact UTF-8 JSON. The manifest records the separate summary expectations and product file digests. Base revisions identify provenance. The local preview files are identified by their own digests.

| Week | Evidence to check |
| --- | --- |
| 1–2 | Forecast Backtest freezes the [predictions](../examples/quarter/forecast.json) on January 6. CRM Diff maps the reversed alias columns to the original keys. Both unit prices reconcile. |
| 3 | Reply Desk cites the marketing opt-out and request for ten seats. REVIEW permits inspection only. Marketing stays blocked for the rest of the quarter. |
| 4–7 | Weekly Close keeps the missing page open through the operator change. Follow the takeover above. |
| 8 | Reply Desk reads two signed editions. Deal Desk finds no feasible 16-seat option. Approval Graph reopens pricing and terms and transfers review to desk-b. Sales Claim Checker returns REWRITE for the old price. The editorial tick is the week number. |
| 9–10 | The March 2 portal notice deadline has passed. Establish delivery separately. The May 1 renewal remains unresolved. |
| 11 | Weekly Close links inbound L1/O1 to R-17 via the fictional register. Compare Lead Routing's stable and shorter W2 shifts. Available minutes fall from 495 to 335. Both base runs have zero breaches. Compare the two runs with one extra service minute each. L1 moves from W2 to W1 and breaches rise from one to two. Recheck capacity. |
| 12 | Approval Graph checks fictional consent for a branch correction. Delivery Recovery stops after the simulated effect. Inspect the attempted state and matching readback. One submission and one effect move north to west. This internal correction supplies no evidence of notice delivery. |
| 13 | Revenue Skills carries forward the commercial holds. Compare the March 31 knowledge cut with April 2 below. |

The separate [label register](../examples/quarter/labels.json) records fictional outcomes by each forecast deadline. At 50 percent or higher the forecast predicts a win. R-17 changes from won to lost on late correction, leaving zero hits instead of one from one eligible prediction. Check that the freeze hash stays fixed. R-09 has an early label but has yet to mature. R-21 is a manual override. R-31 lacks a label. None earns credit. No inference about forecast quality follows from this sample.

## Build a local candidate

From a trusted grouped source parent with the ten specified editions, use a fresh path outside Git and the installation. No release lock or tag changes. Keep this local preview separate from published distributions.

~~~powershell
$zip = Join-Path ([IO.Path]::GetTempPath()) (([guid]::NewGuid().ToString()) + '.zip')
python -I -B -S ai-gtm-co/revenue-skills/quarter.py --package $zip
python -I -B -S ai-gtm-co/revenue-skills/checks/check_quarter.py
~~~

The builder uses fixed ZIP metadata, extracts to fresh temporary storage and compares the entire replay before creating the file. Retain the printed archive and manifest digests independently. The bootstrap script verifies the manifest and every listed file. The archive digest also covers the bootstrap. Preserve the individual licenses, notices and font terms. No artwork, brand rights, fonts or live inputs are included. After release approval, both consumers should use the same immutable ZIP, manifest path, scenario paths, expected results and limitation paragraph at the top of this guide.

## Independent timing protocol

Randomly assign fresh operators to the document-only or guided arm. Use the same ZIP, machine configuration and tasks. Give the guided arm a facilitator who reads the takeover steps without doing them. Record assistance, errors, failures and retries for both arms. Do not reuse operators across arms.

* Start installation with the ZIP and trusted digest available. Stop at the first verified summary.
* Start the first-answer clock there. Stop when the operator correctly names the oldest week-seven item, age, source and owner.
* Start resolution there. Stop after the operator verifies the restored pages and identifies which holds remain and why. Record incomplete attempts separately.

Record elapsed seconds per phase and arm, sample sizes and completion counts. Log machine-only replay timings separately with runtime versions. No human observations have been collected.
