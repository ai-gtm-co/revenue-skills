# Answer reuse and invalidation inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Join drafts and current by answer ID. Each cue identifies the approved question meaning and rule set, including accepted aliases. Carry opaque reader identity, workspace, purpose, work and edition with both rows. Use hashes of the whole note and cited sentence. checked records the draft review. confirmed records whether that earlier review can be substantiated.

The age limit is exclusive. Rewrite has priority over reparse, which has priority over refreshing a citation. RECITE means prepare a fresh citation for a human. No decision supplies or transmits answer text.

## Worked example

After review, A has identical content and a changed extraction rule. B is a candidate for reuse. C has an earlier edition, and E needs a fresh citation because its review is ten days old. D and F still require independent access and edition checks.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
