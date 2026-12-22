# Exact quotation anchor inputs

[Original](../examples/input.json) · [Schema](input.schema.json) · [Revised](../examples/repaired.json) · [Decision](decision.json)

Use anchors for short, single-line plain-text notes. Each answer has one work, edition and body. Supply body_hash and quote_hash as lowercase SHA-256 from the reviewed UTF-8 strings. start counts code points from zero. end excludes the next character. Do not normalize whitespace, accents or punctuation.

This narrow format uses a single space after each period, question mark or exclamation mark. It excludes abbreviations, decimals and embedded sentence punctuation inside the selected span. Split other material into independently reviewed atomic notes first. Set context_ok only after checking the complete note for contradictory or limiting text.

## Worked example

A begins with an accented heading. The approved range starts at code point 19 and ends before 48. Advancing the start by one drops a letter. The result identifies a boundary problem without echoing the source or quotation.

## Coverage

Keep stable, case-sensitive IDs and an independently compiled roster for each table. The steward must confirm the same scope, date and currency, a current validity date and a distinct source. Different source names alone cannot establish independence. If evidence is missing, set `complete` to false. Never construct the register from the export being checked.

Use YYYY-MM-DD dates, integer minor units for money and basis points for rates. A required nullable column still needs a header. Keep unknown values distinct from zero. Work only on approved local copies. The supplied files are fictional.
