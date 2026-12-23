# Export templates

Use the CSV links to save blank UTF-8 headers. Each field guide gives the expected units and a fictional row. Keep the original exports private. IDs can contain leading zeros. Amounts can be decimal values or integer minor units depending on the tool.

[Set up connected reviews](routes.md) · [Open the agent guide](agent-run.md)

## CRM Diff

[Field guide](https://github.com/samuelgtm/crm-diff/blob/main/docs/export-fields.md) · [Required controls](https://github.com/samuelgtm/crm-diff/blob/main/docs/bring-your-data.md)

- [exports/source/accounts.csv](https://raw.githubusercontent.com/samuelgtm/crm-diff/4f360f23404c66e41c9b52257b405b8ce045a43a/templates/exports/source/accounts.csv)
- [exports/source/contacts.csv](https://raw.githubusercontent.com/samuelgtm/crm-diff/4f360f23404c66e41c9b52257b405b8ce045a43a/templates/exports/source/contacts.csv)
- [exports/source/deals.csv](https://raw.githubusercontent.com/samuelgtm/crm-diff/4f360f23404c66e41c9b52257b405b8ce045a43a/templates/exports/source/deals.csv)
- [exports/staged/accounts.csv](https://raw.githubusercontent.com/samuelgtm/crm-diff/4f360f23404c66e41c9b52257b405b8ce045a43a/templates/exports/staged/accounts.csv)
- [exports/staged/contacts.csv](https://raw.githubusercontent.com/samuelgtm/crm-diff/4f360f23404c66e41c9b52257b405b8ce045a43a/templates/exports/staged/contacts.csv)
- [exports/staged/deals.csv](https://raw.githubusercontent.com/samuelgtm/crm-diff/4f360f23404c66e41c9b52257b405b8ce045a43a/templates/exports/staged/deals.csv)

## Deal Desk

[Field guide](https://github.com/MotiveGraph/deal-desk/blob/main/docs/export-fields.md) · [Required controls](https://github.com/MotiveGraph/deal-desk/blob/main/docs/bring-your-data.md)

- [approvals.csv](https://raw.githubusercontent.com/MotiveGraph/deal-desk/0e94eb33902d2dfc5650d60d49dfd957de7bc899/templates/approvals.csv)

## Forecast Backtest

[Field guide](https://github.com/ai-gtm-co/forecast-backtest/blob/main/docs/export-fields.md) · [Required controls](https://github.com/ai-gtm-co/forecast-backtest/blob/main/docs/bring-your-data.md)

- [history.csv](https://raw.githubusercontent.com/ai-gtm-co/forecast-backtest/8b849d263049ab8ae23984cb2ef7d79249ada373/templates/history.csv)

## Lead Routing

[Field guide](https://github.com/samuelgtm/lead-routing/blob/main/docs/export-fields.md) · [Required controls](https://github.com/samuelgtm/lead-routing/blob/main/docs/bring-your-data.md)

- [arrivals.csv](https://raw.githubusercontent.com/samuelgtm/lead-routing/3344626329efc432cc98b0acaee1f4a493d2d742/templates/arrivals.csv)
- [review-links.csv](https://raw.githubusercontent.com/samuelgtm/lead-routing/3344626329efc432cc98b0acaee1f4a493d2d742/templates/review-links.csv) for the combined review · [Matching rules](https://github.com/samuelgtm/lead-routing/blob/main/docs/combined.md)

## Reply Desk

[Field guide](https://github.com/ai-gtm-co/reply-desk/blob/main/docs/export-fields.md) · [Required controls](https://github.com/ai-gtm-co/reply-desk/blob/main/docs/bring-your-data.md)

- [cases.csv](https://raw.githubusercontent.com/ai-gtm-co/reply-desk/b828190f3f87a6b91581d240c72778b34d6d9c20/templates/cases.csv)
- [control.csv](https://raw.githubusercontent.com/ai-gtm-co/reply-desk/b828190f3f87a6b91581d240c72778b34d6d9c20/templates/control.csv)
- [events.csv](https://raw.githubusercontent.com/ai-gtm-co/reply-desk/b828190f3f87a6b91581d240c72778b34d6d9c20/templates/events.csv)
- [plans.csv](https://raw.githubusercontent.com/ai-gtm-co/reply-desk/b828190f3f87a6b91581d240c72778b34d6d9c20/templates/plans.csv)
- [register.csv](https://raw.githubusercontent.com/ai-gtm-co/reply-desk/b828190f3f87a6b91581d240c72778b34d6d9c20/templates/register.csv)

## Revenue Skills

[Field guide](../docs/export-fields.md) · [Required controls](../docs/bring-your-data.md)

- [members.csv](https://raw.githubusercontent.com/ai-gtm-co/revenue-skills/main/templates/members.csv)
- [tables/accounts.csv](https://raw.githubusercontent.com/ai-gtm-co/revenue-skills/main/templates/tables/accounts.csv)
- [tables/owners.csv](https://raw.githubusercontent.com/ai-gtm-co/revenue-skills/main/templates/tables/owners.csv)
- [tables/segments.csv](https://raw.githubusercontent.com/ai-gtm-co/revenue-skills/main/templates/tables/segments.csv)

## Weekly Close

[Field guide](https://github.com/ai-gtm-co/weekly-close/blob/main/docs/export-fields.md) · [Required controls](https://github.com/ai-gtm-co/weekly-close/blob/main/docs/bring-your-data.md)

- [current.csv](https://raw.githubusercontent.com/ai-gtm-co/weekly-close/3e0f2b27a07400e934c3b3472b055fe6eb061815/templates/current.csv)
- [previous.csv](https://raw.githubusercontent.com/ai-gtm-co/weekly-close/3e0f2b27a07400e934c3b3472b055fe6eb061815/templates/previous.csv)

## Structured inputs

These five review steps need linked records or a policy. Run `python -I -B -S agent.py init ../sample` inside the selected tool or module to create a fictional starter folder. Replace the entire example before using private evidence.

- [Approval Graph](https://github.com/MotiveGraph/approval-graph/blob/main/docs/bring-your-data.md) — `queue.json`, `readback.json`, `register.json`
- [Deal Triage](https://github.com/samuelgtm/lead-routing/blob/main/deal-triage/docs/bring-your-data.md) — `branch-queue.json`
- [Delivery Recovery](https://github.com/MotiveGraph/delivery-recovery/blob/main/docs/bring-your-data.md) — `correction.json`
- [Sales Claim Checker](https://github.com/samuelgtm/sales-claim-checker/blob/main/docs/bring-your-data.md) — `delta.json`, `source.json`
- [Wait or Act](https://github.com/MotiveGraph/deal-desk/blob/main/wait-or-act/docs/bring-your-data.md) — `policy.json`
