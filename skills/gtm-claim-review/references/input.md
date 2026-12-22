# Commercial claim review input

Use pseudonymous account and audience IDs. Set `allowed` from the current authority for this exact channel, purpose and recipient. A hold overrides all claim checks. Each approved passage has an immutable ID, exact `text`, authorized scope and nonempty `evidence` list. `evidence` rows have their own scope, active interval and `state` of `current`, `withdrawn` or `pending`. Every item is required. `lines` contain an approved ID and the actual passage supplied for review. Use a new ID for any approved change. Whitespace, numbers and punctuation are material. The script never outputs raw draft text.

Both scope objects must exactly equal the requested account, product, audience and channel. Dates include `valid` and exclude `until`. This structural check provides no proof of semantic accuracy, truth of sources, novelty, lawful permission or whole-document completeness. Compare only a complete decomposition of the supplied draft. Preserve unmatched text as an unapproved line.

## Example files

- [proposal.json](../examples/proposal.json)
