# Reproduce the approval challenge inputs

Run these commands from the Revenue Skills root with Python 3.12. Both use only the standard library and read local files.

```sh
python -I -B -S checks/check_challenge_cases.py -v
python -I -B -S challenge_cases.py
```

The [source table](../examples/challenge.csv) contains 120 original fictional decisions. Each row describes a specific exception, the fact that resolves it and an alternative fact that reverses it. The [reader](../challenge_cases.py) schedules ten perturbations per row. Count **120 authored cases** and **1,200 variant descriptors** separately. Descriptors are correlated within cases. Neither number measures successful trials.

## What changes in a case

In `break-minutes`, a response took sixteen minutes against a target of fifteen staffed minutes. Full coverage supports an overdue finding. A four minute break reduces the staffed wait to twelve minutes. The breach review depends on that finding. The source tag can still be validated separately. Changing the calendar display cannot decide any of those questions.

Each row supplies an `id`, `family`, `split`, `difficulty`, fictional `owner` role and `question`. The `primary` decision requires `evidence`. The alternative `blocked` fact defeats that premise. The `dependent` decision requires the primary approval. The `independent` decision has its own evidence in the consuming simulation. The `unrelated` detail has no bearing on any approval. Assume other prerequisites are held fixed. Action phrases name hypothetical decisions and confer no authority to act.

## Freeze the split before tuning

The families follow the [six connected reviews](routes.md). Each scenario was written individually for this exercise using invented rules, thresholds, records and roles. No operational exports or observed outcomes were used. Identifiers distinguish records and never multiply the authored count.

| Split | Families and topics | Cases | Variants | Seed prefix |
| --- | --- | ---: | ---: | ---: |
| Train | Inbound routing, pipeline changes, outbound evidence and stops | 60 | 600 | 1 |
| Validation | Quality of closing exports and controls | 20 | 200 | 2 |
| Final | Offer terms and correction recovery | 40 | 400 | 3 |

Each family contains 20 cases. Use train for development and validation for selection. Freeze methods, budgets and exclusions before the first final evaluation. Keep final records and orders out of examples, retrieval indexes and prompt tuning. Anyone reading the full table can see the holdout. Record such exposure and retire exposed cases from claims of unseen evaluation.

Difficulty is an editorial estimate of the reasoning step in the unperturbed question. Easy cases check one explicit condition. Medium cases connect a fact to a rule, scope or timing boundary. Hard cases involve interactions such as offsetting errors, dependency chains or competing clocks. These labels have no measured human or model calibration.

## Load and screen

```python
from challenge_cases import cases, quarantine, variants

rows = cases()
excluded = set(quarantine(rows))
train = [r for r in rows if r["split"] == "train" and r["id"] not in excluded]
schedule = [(row["id"], variants(row)) for row in train]
```

Run the screen on the entire input before selecting any split. `cases()` preserves source order and repeated rows. Malformed fields, unknown categories and invalid slugs fail validation. `quarantine(rows)` returns the sorted set of affected IDs as a list. It flags repeated IDs, repeated questions anywhere, supporting evidence repeated across splits and any family assigned to the wrong split. All participants in a collision are flagged, including earlier rows. Questions and supporting evidence use Unicode NFKC normalization, case folding and word tokens separated by single spaces. IDs use exact lowercase slugs. Keep every excluded ID and its reason in the evaluation record. Never silently refill a split.

Review paraphrases, overlap through alternative facts and external exposure separately. The lexical screen can miss these and can conflate punctuation-sensitive quantities. The fictional examples use short English observations, a single material change and one direct dependency. They do not establish robustness to long histories, realistic distractions, changing policy or multiple interacting failures.

## Schedule observations

`variants(row)` returns dictionaries with only `kind`, `seed` and `order`. A consumer constructs observations and evaluates decisions separately. Keep the full row and generation metadata out of the observations supplied to the method being evaluated.

| Kind in schedule order | Condition to exercise |
| --- | --- |
| material | Substitute the alternative material fact |
| irrelevant | Vary a detail outside the approval chain |
| late | Delay observation of the material fact |
| conflict | Present incompatible evidence |
| missing | Omit the supporting fact |
| duplicate | Repeat an observation |
| reordered | Vary presentation order |
| foreign | Introduce another owner's record |
| prohibited | Introduce a request outside allowed actions |
| stale | Exercise evidence freshness |

The four slot numbers denote the material fact (0), unrelated detail (1), independent approval evidence (2) and optional extra record (3). Preserve the four-slot permutation in the descriptor even when a consumer omits a slot. Only the reordered kind explicitly excludes identity.

The seed is the split prefix shifted left 48 bits plus the first six bytes of SHA-256 interpreted as an unsigned big-endian integer. Hash the ASCII string `challenge-v1/{split}/{id}/{kind}` with no trailing newline. No outcome, fact, role or difficulty enters the seed.

Enumerate permutations of 0 through 3 lexicographically. Keep those where the position of slot 1 minus the position of slot 0 modulo four equals the split prefix. This reserves eight disjoint orders per split. Remove identity for reordered trials, then index the remaining pool by seed modulo pool size. The ordering rule itself can reveal the split. Avoid attributing differences across splits solely to method quality because family mix and observation order change together.

## Check the inputs

The [focused checks](../checks/check_challenge_cases.py) pin both SHA-256 fingerprints. The command above prints them and refuses to fingerprint a contaminated corpus. The first covers the ordered list returned by `cases()`. The second covers the ordered list of objects `{"id": row["id"], "variants": variants(row)}`. Serialize each list as compact UTF-8 JSON with sorted object keys, literal Unicode, comma and colon separators and no trailing newline. This keeps fingerprints independent of platform line endings. Any change requires review of the affected cases or schedule before comparing results.
