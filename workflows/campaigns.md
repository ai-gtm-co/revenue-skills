# Which campaign gets credit when a customer pays?

Give every eligible campaign full credit and the report claims **$1,900** on **$900** of attributable wins. A further $500 had no eligible evidence recorded by opening day. The four wins in the [book](examples/book.json) total $1,400. The first error overstates the credited portion. The second leaves money unattributed. Netting them conceals both.

Open **Campaigns to cash** in the [offline workbench](../docs/workbench.html#campaigns), or run the next three commands from the Skills root. Python 3.11+ with SQLite 3.37+ is enough. All amounts below use the fictional USD example.

```sh
python -I -B -S workflows/campaign_cash.py --demo
python -I -B -S workflows/campaign_cash.py --demo --deal O2
python -I -B -S workflows/campaign_cash.py --demo --deal O2 --basis restated
```

## Compare the budget story in one command

Run `python -I -B -S workflows/campaign_cash.py --demo --brief`. Customers paid **$1,385** against invoices. Switching from first to last touch moves **$695** to webinar. The remaining **$490** needs a timing check. Add `--basis restated` to see which late evidence explains it. The account hold still needs a finance review.

For a private book, add `--brief` to the four-file command below. Use `--aggregate` with it to leave out campaign IDs. A hold exits 3. Missing coverage exits 4. For a smaller export of opportunities and campaign touches, start with the [standalone attribution skill](../skills/gtm-campaign-attribution/references/attribution.md).

## Investigate a $500 change

O2 opened on September 27. A partner touch happened on September 20 but arrived in the reporting system on October 2. Search was ineligible. A webinar happened after opening. Compare the two reports without changing the win, invoice or payment.

| Check | Captured by end of opening day | Restated through November 30 |
| --- | ---: | ---: |
| Wins with a qualifying campaign | $900 | $1,400 |
| Unattributed wins | $500 | $0 |
| Full credit claimed by every distinct eligible campaign | $1,900 | $3,000 |
| Credit counted more than once | $1,000 | $1,600 |
| Payments applied to invoices | $1,385 | $1,385 |
| Applied payments without a campaign | $490 | $0 |

The partner gets credit for O2 only when the later evidence is in scope. O2's $520 invoice less a $15 credit leaves $505 billed. A $490 application leaves $15 open. The unused $10 of that receipt stays out of attribution. The account hold survives a change of model.

## Inspect sensitivity before changing spend

```sh
python -I -B -S workflows/campaign_cash.py --demo --model first
python -I -B -S workflows/campaign_cash.py --demo --model last
python -I -B -S workflows/campaign_cash.py --demo --model equal --deal O3
python -I -B -S workflows/book.py --demo --view deals
```

| Applied cash at opening evidence | First day | Equal | Last day |
| --- | ---: | ---: | ---: |
| Search | $745 | $430.83 | $100 |
| Webinar | $0 | $330.83 | $695 |
| Partner | $150 | $133.34 | $100 |
| Email | $0 | $0 | $0 |
| Unattributed | $490 | $490 | $490 |
| **Total** | **$1,385** | **$1,385** | **$1,385** |

First to last moves **$695** of payment credit. Sum the absolute changes and divide by two to count a transfer once. Each campaign's minimum and maximum describe separate model outcomes. Adding the maxima would invent cash. This comparison measures sensitivity to a credit rule. It cannot establish causal lift, return on spend or a budget recommendation.

Inspect O3 to see why the grain matters. One payment applies to two invoices. Another finishes the second invoice and also pays an invoice on O4. Both wins belong to A3. Summing receipt faces per deal would duplicate money. The [SQL view](../warehouse/revenue.sql) uses only the applications on each invoice and rolls those up to orders before joining to wins. The [standalone attribution check](../skills/gtm-campaign-attribution/SKILL.md) independently recomputes equal won credit through the reporting date.

## Bring a reviewed export

Use the [revenue book and control](../schemas/README.md) and two additional local files. Keep original exports and controls separate. Use stable pseudonymous IDs. Neither labels nor matched files authenticate an independent owner.

| Input | Content |
| --- | --- |
| [Campaign paths](../schemas/campaign-paths.schema.json) · [example](examples/campaigns.json) | One opportunity row per win with account and opening date. One row per touch with account, campaign, event date, recording date and eligibility. One row per campaign with spend in minor units for this cohort or null when unknown. |
| [Campaign register](../schemas/campaign-register.schema.json) · [example](examples/register.json) | A steward supplies the scope, date, currency, expiry, completeness and approved lookback. Its openings, permissions and budgets record the independently expected keys and field values. The counterpart keys for the three source IDs are deal, touch and campaign. |

The example register and export are paired fictional fixtures. For an actual review, get the register from a separately controlled source. Generating it from the same export would hide omissions. A false confirmation in both sources can still pass. Keep all files inside a private local workspace.

```sh
python -I -B -S workflows/tabular.py --templates example-book
python -I -B -S workflows/tabular.py --campaign-templates example-paths
python -I -B -S workflows/campaign_cash.py --book example-book --control workflows/examples/control.json --campaigns example-paths --register workflows/examples/register.json --aggregate
```

The template commands require new directories. They write only fictional rows and a one-to-one column map. In a private copy, keep the table names and change the **values** in `columns.json` to map your headers. A blank spend is unknown. A zero is a measured zero. No text, emails or other direct identifiers are needed. The book and paths each accept either a JSON file or a mapped CSV folder. Both controls are JSON files.

```sh
python -I -B -S workflows/campaign_cash.py --book /private/book.json --control /private/control.json --campaigns /private/campaigns.json --register /private/register.json --aggregate
```

## Review rules

- **Scope.** The book and paths share one currency, date, reporting scope and exact set of wins. Match the deal to its account and signed order. Keep one complete customer cohort per run. Each file is limited to 4 MiB, each table to 5,000 rows and each review to 100,000 same-account touch and deal pairs. Split larger cohorts with separate controls. Shared campaign costs must never be added across overlapping cuts.
- **Time.** Use UTC calendar dates. Include events from the lookback boundary through opening day, with recording day on or after the event day. `captured` uses end-of-day knowledge. `restated` permits later recordings through the cut. Neither mode proves intraday order. Withhold ambiguous eligibility upstream.
- **Credit.** Use the distinct campaigns on the earliest eligible day, all eligible days or the latest eligible day. A same-day tie splits across distinct campaigns. Repeated touches never buy extra shares. A touch may apply to several wins on its account. Each win has its own window. A touch decision count is a count of touch and deal pairs.
- **Cents.** Split won, net billed and applied amounts separately. Assign spare cents in stable campaign ID order. Open amounts are the differences between billed and applied shares. Unattributed money stays in its own bucket. Campaign rows plus that bucket must equal the book on all four measures and on held won value.
- **Use.** Check `population` and `state` even after a successful command. UNVERIFIED suppresses all amounts. With CHECKED, a held account or missing campaign evidence keeps the review on HOLD. REVIEW permits internal inspection only. Use `--aggregate` to suppress identifiers. Use `--deal` only when authorized to inspect individual rows. No command posts payments, contacts anyone or changes campaign settings.

To practice a corrected book, add `--simulate order billing cash launch` to `--demo`. The output contains no claim that an advertising channel caused a sale.
