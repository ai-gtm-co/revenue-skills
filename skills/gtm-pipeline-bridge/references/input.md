# Pipeline bridge input

The two CSVs must represent the same export population, cutoff convention and stage mapping. Map a seller CRM’s open stages to `open` and terminal stages to `won` or `lost` before the run. Supply two original snapshots, including records outside the quarter. Exporting only open deals in the quarter erases exit reasons. See [the mapping example](../examples/object-fields-map.json) for a possible header map. The header-only map requires normalized stages. The [weekly mapping](weekly.md) also converts raw stages and amounts from either native export. Both files use the same approved map.

Each amount is a nonnegative decimal with at most two places. Each currency is a three-letter code in this study’s two-place convention. Use one file pair per fixed export unit. `start` and `end` include both endpoints. Dates are ISO calendar days. IDs must persist across the pair. An absent ID is an unexplained snapshot change, never proof of new business or a loss.

## Example files

- [before.csv](../examples/before.csv)
- [after.csv](../examples/after.csv)
- [period.json](../examples/period.json)
