# Motive brief input

`context.json` follows [the commercial context schema](context.schema.json). [The pump retrofit](../examples/context.json) is synthetic. Use the [typed relationship catalog](../scripts/motivegraph/catalog.json) when mapping new inputs. Each listed case is an Opportunity. The owner sets the workspace, purpose, immutable edition and a static list of plausible propositions. Supply `case`, `purpose`, `known` and `effective` in the cut. The two clocks are integers in one documented unit. `known` limits what had arrived. `effective` selects what applied. Records expire exactly at `until`. Facts are claims with active sources. A source means an original evidence family. Keep copies in `copies`.

Each explanation declares one or more `for` and `against` clauses. Every item in a clause is required. Alternative clauses are sufficient independently. Both sides may hold together. `proofs` lists minimal supporting source sets. `cuts` lists minimal family removals that erase support. `needed` gives alternative minimal missing claim sets. These are structural checks conditional on the authored model. No model is a factual attribute of a person. A named question is a prompt for a respectful check, never permission to send.

## Optional constrained handoff

The policy fixes case, purpose, two day numbers, a set of explanation IDs, priced permitted families, review limit and a maximum simultaneous loss count. Omitted sources are forbidden. For each minimal source cut on either side, keep all its members or at least one more than the maximum number lost. The exact solver minimizes review points once per retained family. The result matches the full record's support and opposition bits after the declared losses. This guarantee covers the chosen questions in this fixed graph only. It does not preserve every proof, infer truth or authorize disclosure. Independent source grouping and approval of the final combination belong to the owner.

## Example files

- [context.json](../examples/context.json)
- [cut.json](../examples/cut.json)
