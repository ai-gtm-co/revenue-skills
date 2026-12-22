# Can this evidence still be used?

[Research](../docs/workbench.html#review-research) · [Product claims](../docs/workbench.html#review-positioning) · [Enablement](../docs/workbench.html#review-enablement) · [References](../docs/workbench.html#review-references)

Each review joins four complete inputs at the same cutoff. Open a case, select an ID and switch on one correction. **All corrections** unlocks seven planning cases including the current one. The examples are fictional. Nothing is sent, booked, purchased, published or edited in a source system.

Run these commands from the library root with Python 3.11 or later.

## Allocate research minutes

```sh
python -I -B -S workflows/desk.py research --demo --trace A
python -I -B -S workflows/desk.py research --demo --corrected --memo
python -I -B -S workflows/tradeoffs.py research --demo --memo
```

A shared domain has East and West sites. Confirm East first. A validated unchanged read confirms the same content, but a new extraction rule still calls for a fresh parse. Require the same account, site, source, body and rule in the collected reports. Repeated articles from one origin count once. A contrary active report overrides any number of positive copies.

| Minutes | Investigation IDs | Points | Why it changes |
|---:|---|---:|---|
| 25 | B, E | 105 | A and E would take five minutes too long. |
| 30 | A, E | 113 | A replaces B. |
| 35 | A, B | 132 | Combining the two larger jobs now fits. |

C stays on watch. D is restricted. F is disputed. INVESTIGATE puts a source check on the queue. It makes no assertion about the underlying event. Maintain the origin register independently of publication names. A false independence claim can still inflate the queue.

## Follow a claim into translated assets

```sh
python -I -B -S workflows/changes.py positioning --demo --record e-es --memo
python -I -B -S workflows/desk.py positioning --demo --corrected --trace e-es
python -I -B -S workflows/tradeoffs.py positioning --demo --memo
```

A increases from 20/100 to 25/100. One hundredth of a percentage point is a basis point. The difference is 500 basis points, equivalent here to a 25% relative rise. The approved language must identify which comparison it makes. Review the translated page and the derived email together. The email can show the newest revision while inheriting an older parent.

Use the same claim revision and audience ID in the release, measurement and translation registers. A direct derivative ID must match its translated copy. Every derivative has one parent or is a direct translation. The review follows the path to that translation and blocks cycles. A placement with several claims needs one row per claim. The pilot bucket is 2400. A rollout cap of 2400 excludes it and 2401 includes it. A narrower rollout can require new wording even when the arithmetic stays correct.

## Recheck a sales answer without returning a quotation

```sh
python -I -B -S workflows/anchor.py --demo
python -I -B -S workflows/desk.py enablement --demo --corrected --trace D
python -I -B -S workflows/tradeoffs.py enablement --demo --memo
```

| Request | Outcome | Reason |
|---|---|---|
| A | REPARSE | Identical content, changed extraction rule |
| B | REUSE | Same reader, scope, question, source, rule and recent review |
| C | REWRITE | Prior answer cites an older edition |
| D | DENY | Grant revoked on the decision date |
| E | RECITE | Review window elapsed. Prepare a new citation. |
| F | NO_EDITION | A later withdrawal blocks fallback to the earlier edition |

Use `python -I -B -S workflows/anchor.py --files note.txt sentence.txt` for two authorized local UTF-8 lines. The locator accepts one unique complete sentence, returns two digests and zero-based code point offsets, and leaves `context_ok` false. It omits both texts. Inspect the surrounding sentence, compare the suggestion with the independent citation register and confirm the reviewed edition before setting that flag in the quotation input. An exact match alone cannot validate an answer. The one-line format and punctuation limits are in the [anchor contract](../skills/gtm-quote-anchor/references/input.md).

Knowledge stewards must already have access to any note used for this review. The recipient's current reader check is separate. Use opaque IDs and keep sources private. Never convert a previous cache hit or REVIEW into authorization.

## Match references without double-booking

```sh
python -I -B -S workflows/desk.py references --demo --corrected --trace O1
python -I -B -S workflows/tradeoffs.py references --demo --memo
```

O1 would choose A in isolation. Assigning B to O1 frees A for O2. C fits O3. O4 remains open even after all four controls check out. A withdrawal and an incompatible grant both matter. A prior open invitation keeps F unavailable. Reducing the team contact cap to one removes B and changes both O1 and O2.

A grant and the outcome record must refer to the exact story edition. The matching step requires the same audience, market, channel and planned date. It maximizes distinct requests covered first and fit points second. Fit points describe a rubric. Do not treat them as revenue. Capacity is measured today and needs another check before any invitation. A favorable or unfavorable outcome can be comparable. No advocacy claim is generated.

## Try local CSVs and keep the decision record

```sh
python -I -B -S workflows/desk.py references --templates first
python -I -B -S workflows/desk.py references --templates second --corrected
python -I -B -S workflows/desk.py references --read second/tables --registers second/registers --aggregate
python -I -B -S workflows/changes.py references --folders first second --warehouse review.sqlite
python -I -B -S workflows/tradeoffs.py references --read second/tables --registers second/registers --warehouse choices.sqlite
```

Choose fresh paths. Use the same commands with `research`, `positioning` or `enablement`. Edit the CSV headers through each `columns.json` map. Keep separate, independently compiled registers under `registers`. A new population, scope or comparison basis requires a fresh review. A held baseline cannot support policy comparisons. Every challenge changes one stated assumption and leaves the source rows untouched.

The [review model](../warehouse/reviews.sql) stores actions, reasons and scalar observations. The [scenario model](../warehouse/scenarios.sql) preserves proposed selections, movements and measurements. Run the matching queries in [review examples](../warehouse/evidence-review.sql) and [planning examples](../warehouse/evidence-planning.sql) against their separate stores. Neither store includes raw bodies, email text or customer names. Record and selection IDs may still be sensitive.

An unresolved input produces HOLD. Missing coverage or a required crosswalk withholds the linked metrics. REVIEW means a human can inspect a consistent example. WITHHOLD, DENY, RESTRICTED and NO_FIT remain valid decisions after every correction.
