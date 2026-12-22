# Forecast audit input

Supply one frozen prediction per deal for the same binary outcome, for example won by quarter end. Probability is a decimal in [0,1], with up to six places. `owner` is a stable team or territory ID. All `issued` dates must precede or equal `freeze`. The target window ends on `horizon`, strictly after freeze. `as_of` may precede the horizon. `label` is `1` for won by horizon or `0` for a fully adjudicated miss. `reported` is the first day that final label was available. Both fields may be empty. Earlier events require a separately adjudicated label after horizon under this contract. Use ISO calendar days.

Open labels contribute both possible outcomes to partial-identification bounds. Brier loss is squared error, lower is better. Labels available after the evaluation cutoff cannot influence these results. Bins are fixed fifths of the probability range, upper endpoint exclusive except for the last bin. Independent confidence intervals are deliberately omitted because deals may share an account or operating shock.

## Example files

- [forecast.csv](../examples/forecast.csv)
- [cut.json](../examples/cut.json)
