# Should we change next month’s campaign budget?

Choose either opportunity value or independently reconciled applied payments. Compare campaign credit under three models on the same opportunities. A transfer of credit tells you how sensitive the report is to the rule. You still need a credible comparison group, spend and margin to estimate what the campaign added.

## Run a private review

Use [the CSV mapping guide](input.md) and an independently supplied roster. Map `amount` as `exact` in integer minor units. For USD 1200.50, supply 120050. Check the account key and lookback window. The command also accepts `--input PRIVATE/input.json` for a single reviewed packet.

~~~sh
python -I -B -S scripts/attribution.py --demo --private
python -I -B -S scripts/attribution.py --csv PRIVATE/projection.json --register PRIVATE/scope.json --roster PRIVATE/roster.csv
~~~

In the first example, $100.01 moves from one campaign to another and $40 has no qualifying touch. All three models cover the same $140.01 of opportunities. The first run exits 3 because a link is missing. Do not call opportunity value cash.

## Separate late evidence from a change in buyer behavior

Add `--history PRIVATE/history.csv` using [this header](../examples/history.csv). Include every touch once. Use the first UTC date the record was available. Supply the opportunity ID for an explicit deal link. Leave it blank for an account match. Matched deals must belong to the same account. Use `--restated` on a second run to include evidence recorded after opening but known by the reporting date.

Each model looks back from opportunity creation. First and last divide credit among distinct campaigns on the earliest or latest eligible day. Equal splits it across all distinct eligible campaigns. A repeated touch never buys a second share for the same campaign. A single account-level touch can qualify for two opportunities. That creates a hold until the reviewer can verify the link. Without recording dates the output says **event dates only**.

An event recorded on creation day counts as known by that day, with intraday order unknown. The ordinary agent, detail and before/after commands use account matches and event dates only. They cannot apply deal links, test shared evidence or reproduce an opening view. Changing credit after new evidence arrives does not establish incremental sales.

## Repair a roster discrepancy

~~~sh
python -I -B -S scripts/attribution.py --input examples/hold.json --private --json
python -I -B -S scripts/compare.py --before examples/hold.json --after examples/repaired.json --private
~~~

Both return UNVERIFIED (4) and withhold measures. Read `differences.opportunities.ids.missing` in the first and the corresponding `diagnostics.before.differences` in the second. Look for `missing`, `extra` and `duplicate` in both tables. Counts are distinct IDs. Unverified comparisons omit the lists unless you specify `--private`. A successful before/after comparison contains IDs by default, so use `--aggregate` for counts alone. Keep individual IDs and traces in approved private storage.

Malformed columns, duplicate CSV rows and incorrect history or payment keys are INVALID (2). Consult the JSON error with `--private` for available discrepancy IDs. Repair and re-export the full population, including ineligible events. An incomplete register can hide omissions in both feeds.

Add `--review-date YYYY-MM-DD` when checking evidence after the cutoff. The control must cover that date inclusively. A later meeting does not move the evidence cutoff. A stale control withholds all credit.

## Use payments instead of pipeline

Ask finance for [net payments applied per opportunity](../examples/applied.csv) as of the same date, with one row per opportunity including explicit zeroes. Exclude unapplied receipts, reconcile reversals before summarizing and use a single currency. Pass the independently reconciled total in decimal currency units. The value below illustrates the command. Substitute the actual total.

~~~sh
python -I -B -S scripts/attribution.py --input PRIVATE/input.json --history PRIVATE/history.csv --applied PRIVATE/applied.csv --applied-total 1385.00 --private --json
~~~

The comparison verifies keys, currency, date and the supplied total. It cannot detect two offsetting allocation errors. For invoice, credit and payment application checks, use the [campaign ledger](https://github.com/ai-gtm-co/revenue-skills/blob/main/workflows/campaigns.md). Negative net payments require a separate finance review.

## Read the decision

The default brief omits campaign and deal IDs. For the analyst, `--private` shows each campaign’s first, equal and last amounts. Add `--json` for the contributing touch IDs, exclusion reasons and allocations by opportunity. Net gains across campaigns count a shift once. Offsetting swaps between deals can cancel in the aggregate. Keep private output out of shared channels.

REVIEW (0) still needs judgment. INVALID (2) means repair the files or total. HOLD (3) means investigate missing or shared evidence. UNVERIFIED (4) blocks the comparison. No command changes spend or writes to a CRM.
