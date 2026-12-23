# Revenue Skills export templates

Save the raw CSV files under the paths below in a private packet. In a full checkout they are already in `templates/`. The blank files contain headers only. Keep IDs as text, use UTF-8 and ISO dates, and check units before mapping. Examples are fictional.

[Required control files](bring-your-data.md#input-map) · [Review a column mapping](agent-run.md#reuse-an-export-layout)

Supply these companion files from the same review scope where applicable. `scope.json`, `tables/columns.json`

## members.csv

[Download blank CSV](../templates/members.csv) · [See populated example](../workflows/examples/steward/members.csv)

| Header | Meaning | Example |
| --- | --- | --- |
| `table` | Name of the independently checked table | `accounts` |
| `id` | Record key in the named table | `A1` |

## tables/accounts.csv

[Download blank CSV](../templates/tables/accounts.csv) · [See populated example](../examples/handoff/tables/accounts.csv)

| Header | Meaning | Example |
| --- | --- | --- |
| `id` | Stable identifier for the record in this table | `A1` |
| `external` | External account reference used to check duplicates | `OR-101` |
| `area` | Territory key | `East` |
| `owner` | Responsible owner reference | `R1` |
| `segment` | Segment key | `MM` |
| `updated` | Last update date | `2026-11-28` |
| `permission` | Access decision from the source | `allow` |
| `amount_minor` | Integer value in the currency’s minor units | `60000` |

## tables/owners.csv

[Download blank CSV](../templates/tables/owners.csv) · [See populated example](../examples/handoff/tables/owners.csv)

| Header | Meaning | Example |
| --- | --- | --- |
| `id` | Stable identifier for the record in this table | `R1` |
| `area` | Territory key | `East` |
| `active` | Owner availability, true or false | `true` |

## tables/segments.csv

[Download blank CSV](../templates/tables/segments.csv) · [See populated example](../examples/handoff/tables/segments.csv)

| Header | Meaning | Example |
| --- | --- | --- |
| `id` | Stable identifier for the record in this table | `SMB` |
| `enabled` | Segment availability, true or false | `true` |
