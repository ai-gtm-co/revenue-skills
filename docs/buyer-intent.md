# Check a buyer correction before reviewing a quote

A fictional buyer changes twelve seats to nine, keeps SSO and opts out of marketing. The earlier quote is stale. The new quote still needs an editor. Marketing remains blocked. No command authorizes contact, applies suppression, sends a message or changes a business record.

## Replay the example

Run from Revenue Skills with Python 3.12, Node.js 22.18 and the [locked companions](../tools/routes.lock.json). Use `..` for flat siblings or `../..` for grouped checkouts. Choose an unused local destination under an existing private parent outside Git. Use fictional inputs only. Protect temporary storage and the JSON output, which includes the exact cited text.

~~~sh
python -I -B -S setup_routes.py all --check --tools-dir ../..
python -I -B -S buyer_intent.py demo ../private/buyer --tools-dir ../..
python -I -B -S buyer_intent.py review ../private/buyer/case.json --tools-dir ../..
python -I -B -S buyer_intent.py review ../private/buyer/case.json --proposal ../private/buyer/proposal.json --decisions ../private/buyer/decisions.json --tools-dir ../..
python -I -B -S checks/check_buyer_intent.py --tools-dir ../..
~~~

The demo creates `case.json`, `proposal.json`, `decisions.json` and `report.json`. Only the demo supplies scripted decisions. The three example reviews above intentionally exit 3 (HOLD). Without decisions every field awaits review. With the fictional decisions the stale quote and the campaign stay on hold. Exit 0 means REVIEW, READY or SCORED. Exit 2 means INVALID. Never use missing or invalid evidence to clear a restriction.

| Draft | Result | Check |
| --- | --- | --- |
| original | HOLD | Its evidence digest precedes the correction. The latest confirmed quantity contradicts twelve. |
| corrected | REVIEW | The buyer requested pricing. Nine seats and SSO match the latest cited bytes. |
| campaign | HOLD | The same facts cannot overcome the marketing restriction. |

The demo also replays the [branch correction route](routes.md#trace-a-correction). Its queue and readback have a separate identity. The branch receipt under `independent_correction` cannot grant buyer or quote approval.

## Review one field at a time

1. Use the generated `buyer-case/1` as a template. Keep `fictional` true, one case ID and one to sixteen buyer messages. Each source and edition pair must be unique. Retain previous messages. Use increasing UTC occurrence and receipt clocks with seconds and a trailing Z. Every message must have occurred by receipt, arrived by `as_of` and remain accessible strictly beyond that cut. Each body is limited to 16 KiB of UTF-8.
2. Run `review` on the case. The last message supplies the current facts. Inspect `prior`, `quoted`, `negations`, `superseded`, `alternatives` and `restrictions`. In `fields`, `seats` is a positive integer up to one million, `sso` a boolean and `quote` true for a supported request. A missing value requires a null span and an abstention reason. A missing quote request conveys no permission.
3. Copy `template` into a new JSON file for a `buyer-proposal/1`. Leave a deterministic proposal unchanged. For human entry set `method` to `human` and leave both model revisions null. For a recording use `recorded` with nonempty `model_revision` and `prompt_revision` IDs. Preserve `case_id` and `input_sha256`. Supply all three fields. To decline a field use `{"value":null,"span":null,"abstain_reason":"withheld"}` or `refusal`.
4. Each asserted value needs its exact span. Use zero-based start and exclusive end in the untouched UTF-8 message, the slice text and lowercase SHA-256, source, edition, speaker and all three message timestamps. Check the complete phrase and surrounding context. In the demo, bytes [48, 55) identify `9 seats` after a multibyte character and CRLF. A matching number inside history, a superseded mention or an unverified competing count cannot support the field. A mismatched citation becomes `unsupported`. A malformed contract is invalid.
5. Supply the file with `--proposal`. Inspect the verified `fields` and copy `decision_template` into a separate file. Use a fictional reviewer ID and change only verified fields from `withhold` to `accept`. Run again with both files. `accepted` lists each retained field independently. For example, withholding seats preserves an accepted SSO requirement and holds the drafts. A change to the proposal requires fresh decisions.
6. Review the source restriction separately. The strongest restriction across editions survives omission, a proposed `clear`, refusals and partial decisions. `marketing` blocks campaign use. `all` and `unknown` hold every draft. `clear` means the rules found no restriction. There is no contact grant. Retain any restrictions already known outside this exercise.

Complete lines such as `Seats: 8`, `SSO: no` and `Quote: requested` are available under `alternatives` for explicit human or recorded entry. Deterministic extraction leaves these for manual review. A conflict still blocks the field. The supported forms are deliberately narrow. English number words from one to twelve and phrases such as `keep SSO` can support field review. The native claim bridge requires its own matching evidence before any draft can advance.

An opt-out can span a single line break within a phrase. For example, splitting `Do not contact us` after `not` still blocks all contact. The citation includes the original line break. A separate line about marketing cannot narrow that stop. Quoted text, history and blank lines interrupt the match. Numeric and written ranges such as `nine to 12 seats` require clarification. Neither endpoint becomes the seat count.

## Recheck every draft after a change

Supply zero to twelve cards in `drafts`, each with a unique `id`, `purpose` (`requested_quote` or `marketing`), typed `seats` and `sso`, exclusive `expires_at` and `evidence_sha256`. Bind the card to the pair `[case_id, messages]` at drafting time. Preserve that digest on an older card. For a new edition append the buyer message, advance the cut and regenerate proposals, decisions and the review. The case digest covers the whole case including its cards. Object hashes use SHA-256 over `json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()` in Python. Span hashes cover raw bytes.

The [adapters](../workflows/buyer_tools.py) check whole companion trees before and after execution. They run Reply Desk's `extract` on the original messages and reconstruct a temporary native `reply-evidence/1` confirmation from exact accepted matches and source restrictions. The fictional desk context and plan catalog come from the pinned example. Partial evidence, extra unmatched findings, ambiguous scope or a native hold prevent a confirmed receipt. The runner invokes `buyer_claims.py` on each eligible structured card with the pinned example's `onboarding` editorial register, `reviewer` claim and independent editorial tick 24. The outer claim decision also checks the entire history and the earliest expiry. Use that decision even if the nested native fact comparison passes.

The exercise checks structured facts only. It cannot authenticate the speaker, consent, a model run, a reviewer or the completeness of a supplied history. It cannot validate arbitrary product promises or free-form draft text. Only the latest message supplies facts, so repeat any continuing requirements explicitly in a correction. The English rules recognize common quote markers, inline quotations, negations and opt-outs. They can miss unconventional wording, mixed speakers, languages and unusual thread formatting. Review the original before interpreting a result.

## Score a blind batch

~~~sh
python -I -B -S buyer_intent.py blind --tools-dir ../..
python -I -B -S buyer_intent.py score --tools-dir ../..
python -I -B -S buyer_intent.py score --recorded ../private/recording.json --tools-dir ../..
~~~

The last command is optional. Provide only the `cases` array from `blind` for extraction. The [60 fictional replies](../examples/buyer-intent/replies.json) use opaque IDs. The [reference key](../examples/buyer-intent/labels.json) holds classes, expected values and split membership separately. Six classes each contribute six development cases and four held-out cases. The split is an authored fixture, publicly inspectable and unsuitable for claims about unseen production data. Keep the key out of extraction and freeze the complete predictions before inspecting results. The scorer checks both edition hashes, freezes predictions before loading labels and reports input, implementation, prediction, label and companion identities.

For recorded outputs supply `{"schema":"buyer-recording/1","proposals":[...]}` with one `buyer-proposal/1` per blind case, one model and prompt revision pair, and explicit abstentions for refusals. An ID, revision or digest mismatch invalidates the comparison. The adapter has no provider connection. Without a file the model is `UNAVAILABLE`. With a file it reports the unverified recording as supplied and after source checks. The extraction-only comparison scores the proposed restriction. The verified comparison always uses the source restriction.

Each method reports totals, development and holdout results, with a class breakdown at each level. Every metric has a numerator, denominator and rate. An empty denominator yields null.

| Metric | Numerator | Denominator |
| --- | --- | --- |
| Field accuracy | Correct typed values | Non-null reference facts |
| Unsupported facts | Asserted values with wrong labels or unverified evidence | All asserted values |
| Abstentions | Empty field decisions, including correct absences | Three field slots per reply |
| Correction burden | Missing, unsupported or wrong facts plus wrong restriction scopes, once per slot | Four slots per reply |
| Restriction misses | Explicit restrictions weakened or missed, including unresolved scope | Reference marketing and full stops |
| Restriction scope errors | Any scope mismatch, including excessive restriction | Replies |

The [focused suite](../checks/check_buyer_intent.py) also exercises adversarial inputs and a separate fixed restriction set. On the 24 held-out fictional replies the deterministic run matched 30 of 33 required facts, emitted zero unsupported facts in 30 assertions, abstained on 42 of 72 slots, needed three corrections in 96 slots and missed zero of nine explicit restrictions. The full 60 had zero misses in 21 explicit restrictions. These are fixture checks. Correction counts do not measure labor, adoption or time saved. Keep human entry wherever assisted review costs more. No model result or measured review cost accompanies this example.
