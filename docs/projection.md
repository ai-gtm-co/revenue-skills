# Map a wide CSV export

Most CRM reports contain fields that the analysis should never see. Choose the columns you need, list every column you intend to discard and check the population against a separate register. The mapper can prepare files for all 105 typed reviews.

Request only approved columns before exporting. The mapper reads a complete local CSV before the selected columns are written. Keep the original file and temporary storage private. Even `--aggregate` can reveal individual amounts through comparison. [Check the output limits](../SECURITY.md#what-the-output-can-reveal) before sharing a result.

[Choose a skill](../CATALOG.md) · [Run a check](../workflows/operate.md) · [Use the CRM example](bring-your-data.md) · [Review the mapper](../workflows/intake.py)

## Working from a copied skill

Use the [standalone CSV commands](agents.md#use-an-export) for a blank template, original filenames and field diagnostics without the library. The projection format is the same. The full library procedure below can also produce a normalized folder for further analysis.

## Start with a working example

Run from the library root in a private location with Python 3.12. Each destination must be new.

~~~sh
python -I -B -S workflows/intake.py --skill gtm-data-quality --init ../wide
python -I -B -S workflows/intake.py --skill gtm-data-quality --source ../wide --register ../wide/practice-register.json
python -I -B -S workflows/intake.py --skill gtm-data-quality --source ../wide --register ../wide/practice-register.json --out ../mapped
python -I -B -S workflows/operate.py data-quality --tables ../mapped --register ../wide/practice-register.json --memo
~~~

The first command creates a fictional wide export. The second inspects the map and roster without writing anything. The third creates three narrow CSVs and a canonical header map. The final command runs the data quality review. Its expected exit is 3. Two duplicate candidates carry $470 of exposure. The example register is for the fictional case only.

| File | Rows in practice | Columns kept | Columns removed |
| --- | --- | --- | --- |
| accounts.csv | 8 | 8 | 1 |
| owners.csv | 4 | 3 | 1 |
| segments.csv | 3 | 2 | 1 |

## Map the real headings

1. Choose a typed review in [the catalog](../CATALOG.md). Change the skill ID on the first three commands to create and inspect that skill's own map. The last command above is specific to the CRM data quality workflow. For any typed skill use the general command below.
2. Copy only the editable projection.json into a separate authorized folder with the required CSV filenames. Replace the example scope, date, currency and parameters. Keep the skill schema and destination field names fixed. Supply only the permitted rows and columns.
3. In each table, map every destination field to exactly one source header. List unused column names in its discard array. A new column forces a review. Field matching is exact. Case or Unicode lookalikes that normalize to the same header are rejected.
4. Ask the steward for an independently assembled register covering this exact period and scope. Use the steward command in [the export procedure](../workflows/operate.md). Do not infer the roster from the report under evaluation.
5. Inspect first. Check the selected and discarded counts. Then repeat with a fresh destination. Keep the raw report, mapping, register and normalized files under the same access controls.

Run the general evaluation for any typed skill, using the full skill ID in both steps. Replace PRIVATE with your own approved folder.

~~~sh
python -I -B -S workflows/intake.py --skill gtm-data-quality --source PRIVATE/source --register PRIVATE/register.json --out PRIVATE/mapped
python -I -B -S workflows/exports.py --skill gtm-data-quality --read PRIVATE/mapped --register PRIVATE/register.json --aggregate
~~~

The evaluation command returns a JSON decision. Read its state even when the interpreter exits successfully. CHECKED and MAPPED only describe intake.

## Choose each conversion

| Format | Input | Result |
| --- | --- | --- |
| `exact` | Canonical text, boolean true or false, or an integer in the contract's unit | No trimming, case changes or guessed conversions |
| `major-2` | Unsigned decimal text such as 250.00 for an integer field ending in `_minor` | 25000 in a currency with two minor digits |
| `yes-no` | Lowercase yes or no for a boolean field | true or false |

Only choose major-2 if the source and destination use the same currency and its unit scale is 100. The tool cannot determine currency conventions. It rejects exponents, grouping, symbols, rounding, signs and excess precision. Retain leading zeros on opaque identifiers by keeping them as text. Empty cells are valid only where the schema allows them.

This fragment shows two entries in an accounts field map. Retain the rest of the generated fields.

~~~json
{
  "external": {"header": "CRM External ID", "format": "exact"},
  "amount_minor": {"header": "Booked USD", "format": "major-2"}
}
~~~

## Diagnose a stop

| Result | What to check |
| --- | --- |
| AMBIGUOUS_HEADERS | Empty or duplicate header, repeated mapping, invisible character or normalized name collision |
| HEADER_DRIFT | An unreviewed column appeared or an expected one disappeared |
| CELL_FORMAT | Use the table, destination field and one-based data record number. The original cell is withheld. |
| CHECK_CONTROL_OR_POPULATION | Obtain the matching cutoff, membership, currency and scope from the steward |
| CHECK_FILE_OR_SCHEMA | Check the file names, encoding, JSON shape and the selected skill |
| CHOOSE_NEW_FOLDER | Choose an unused path outside the repository under an existing private parent |

Use UTF-8 comma-delimited files with one header row and up to 512 columns. The source CSV limit is 4 MiB per table. The normalized JSON must also fit within 4 MiB and the selected schema's limits. The mapper rejects tabs, embedded line breaks and spreadsheet formula prefixes in selected fields. Treat CSV as data. Avoid opening operational files as spreadsheets.

Inspect the exact files again if anything changes between inspection and preparation. A write failure can leave an incomplete folder. Choose a new location and rerun. This local preparation step cannot validate live source permissions, detect an incorrect business meaning or infer whether two exports are independent.
