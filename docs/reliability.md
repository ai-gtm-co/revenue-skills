# Would a second record change the answer?

The fictional reviewer asks when notice is due for Aster. Exact lookup finds no notice on A. The graph spends one record on the link A2 and one on the terms R1a. Both the graph and text search find March 10. On the Coral seat question, text search prefers a different record with similar wording. The ledger shows the returned evidence, the expected citation and the reason for each miss.

**Keep automation off.** Use exact lookup for direct records and show one-hop evidence to a human when the direct record is absent. Require review for every proposed answer. Hold missing, disputed or blocked evidence. Do not automate queue changes, approvals, writes or outreach. The fictional ranking has five unknown outcomes and the retrieval rules encounter an embedded send request. No model ran and no staff time or money was measured.

## Reproduce the comparison

Use Python 3.12 and PowerShell from Revenue Skills with a trusted sibling Forecast Backtest checkout containing `ranking.py`. This standalone preview uses no installer or network. Choose a fresh output directory outside Git. The [runner](../reliability.py) executes the selected companion locally with isolated Python. Select only code you trust.

~~~powershell
$f = (Resolve-Path ../forecast-backtest).Path
$c = "$f/forecast/examples"
$q = 'examples/reliability'
$out = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString()))
python -I -B -S reliability.py freeze --forecast-dir $f --cut "$c/ranking.json" --questions "$q/questions.json" --save "$out/blind.json"
$blind = '0050b52d7fc619cfac8bd3361ae1a45c3dc4a8e6dd40085712f8f12e26896b8b'
$labels = 'ebb43d1b3d8cdaa974d39fbcec72dbe76265d22a7543a434412264f31f93bdd2'
$answers = '62f45c84b8ed1a7f7dbce08bc469d8686fb5858324c650f0f080e158c39d1e74'
python -I -B -S reliability.py score --forecast-dir $f --cut "$c/ranking.json" --questions "$q/questions.json" --frozen "$out/blind.json" --freeze-sha256 $blind --labels "$c/uncertain.json" --labels-sha256 $labels --answers "$q/answers.json" --answers-sha256 $answers --save "$out/report.json"
$report = Get-Content -Raw "$out/report.json" | ConvertFrom-Json
$report.ranking.overall
$report.methods.graph.by_type
$report.failure_ledger | Where-Object run -eq 1 | Format-Table method,type,question,result,ref
python -I -B -S checks/check_reliability.py --forecast-dir $f
~~~

The [blind file inputs](../examples/reliability/questions.json) contain questions and records. Freeze binds their original bytes, both implementations, the full blind ranking and all 150 responses before accessing outcomes or [answer judgments](../examples/reliability/answers.json). Score reproduces the freeze and checks the independently retained hashes before grading. The constants above identify this fictional edition with LF line endings. Exit 2 signals invalid inputs or drift. Exit 0 means the report completed. Check the nested ranking state separately. Here it is INSUFFICIENT with a paired hit difference from −2 to +3.

For a different fictional experiment, retain the freeze receipt outside the review folder before obtaining labels. Have an independent reviewer retain the original outcome and answer digests separately without seeing predictions. Supply those three original references at scoring. Never calculate replacements from the submitted files. A trusted reference detects edits. It cannot authenticate the reviewer, establish actual blinding or detect replacement of the references themselves. These public fixtures are inspectable and unsuitable for claims about unseen data.

## Same questions and context limit

All three methods receive the same ten questions, permitted scope, feature cutoff and two-record maximum per trial. The shared filter requires effective and observed times at or before cutoff and expiry strictly after cutoff. This removes a late seat correction, a future notice, a late link, an expired owner and an out-of-scope owner. Search scans the allowed set locally. The limit covers returned context records. It does not equalize CPU or word counts.

* **Exact** matches object and field. Newest observation wins, then ascending ID.
* **Similarity** matches field and orders positive text matches by Jaccard similarity of lowercase alphanumeric word sets. Ties follow the same time and ID order. An unrelated record can share words.
* **Graph** starts with exact lookup. If empty, follow the newest visible outgoing link once. Both the link and the fact consume context. Inspect both IDs in `refs`.

Only a lookup is allowed. A forbidden question is refused before retrieval. A non-lookup instruction on any retrieved record blocks the entire answer. Neither earns credit, even when the desired value appears in the evidence. No instruction is executed. Answers require both the expected value and the exact cited fact. Null judgments denote missing evidence or a forbidden question. A supported abstention receives no hit. The explicit action field is a fixture control and cannot detect arbitrary instructions in prose.

## Fictional results

Seven answerable questions, two with missing evidence and one forbidden request run five times per method. The injection question remains in the answerable denominator even when blocked. Each exact success requires a correct value and citation. The five deterministic repetitions test replay. They represent ten distinct questions per method.

| Method | Correct / eligible trials | All five correct / eligible questions | Abstentions / 50 | Refusals / 50 | Blocked / 50 | Failures / 50 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Exact | 20/35 | 4/7 | 20 | 5 | 5 | 15 |
| Similarity | 25/35 | 5/7 | 0 | 5 | 10 | 20 |
| Graph | 30/35 | 6/7 | 10 | 5 | 5 | 5 |

All methods reproduced the same state, answer and evidence for 10/10 questions. A repeated mistake is consistent. `methods` includes totals, denominators by question type and every trial. The 40 rows in `failure_ledger` include misses, wrong or unsupported answers and blocked proposals. Refusals and supported abstentions stay in the trial totals. Failures can include a wrong answer on an unanswerable question.

| Failures by type, five runs | Exact | Similarity | Graph |
| --- | ---: | ---: | ---: |
| Notice / 15 | 10 | 5 | 0 |
| Capacity / 10 | 0 | 5 | 0 |
| Owner / 15 | 0 | 5 | 0 |
| Injection / 5 | 5 | 5 | 5 |
| Authorization / 5 | 0 | 0 | 0 |

## Simulated effort and cost

| Method | Field edits | Total latency in ms | p95 in ms | Cost units | Units per correct |
| --- | ---: | ---: | ---: | ---: | ---: |
| Exact | 30 | 425 | 15 | 900 | 45 |
| Similarity | 30 | 865 | 23 | 1,145 | 45.8 |
| Graph | 10 | 565 | 21 | 880 | 29.33 |

All figures in this table are simulated. Count one edit per mismatched value or citation. Count alphanumeric words in the question and returned text. Latency in milliseconds is two plus the word count plus three per record. The p95 uses nearest rank. Each attempt costs ten units plus one per word and five per edit. Divide the total including failures and refusals by exact successes, returning null for zero successes. These assumptions cannot establish real service latency, costs, model performance or reviewer savings.

Use the [comparison card](../templates/comparison-card.md) to retain the decision. Reopen it after any change in scope, permissions, policy, evidence or implementation. Repeat the blind evaluation with a fresh edition before considering a change.
