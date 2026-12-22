# Policy experiment review input

One independently randomized operating cluster per row. `cluster` is a unique ID. `arm` is the assigned policy. `p` records its true assignment design across arms, before observing outcomes. `mu` contains bounded fixed predictions for both target arms, fitted independently of evaluation assignments. `outcome` lies in [0,1], with higher better, or is null if unresolved. The study declares `design` as `randomized-cluster` and `frozen` as true. `baseline`, `candidate` and `alpha` are predeclared. Use lower-case labels. A fair randomized matched-pair log has a different dependence structure. Do not feed its two sides into this independent-cluster estimator.

The effect estimate averages augmented inverse probability contrasts within clusters. Its finite-sample interval uses ranges over possible assignments and outcomes. A large radius is informative. Self-normalized IPS is descriptive, the direct estimate is model dependent and realized effective sample size is a diagnostic. A no-hit arm, zero or tiny support, an incomplete outcome or design warning warrants investigation. This check cannot verify the assignment mechanism or interference from the log alone.

## Example files

- [input.json](../examples/input.json)
