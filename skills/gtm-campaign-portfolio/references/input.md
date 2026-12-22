# Campaign package allocation inputs

[Original](../examples/input.json) · [Input schema](input.schema.json) · [Revised](../examples/repaired.json)

Supply at most twelve packages per decision. Exclude a package if its economics are unconfirmed. Each set may include at most one package per lane. Modeled net equals total supplied benefit less total spend. Prefer higher net, then lower spend, fewer packages and lexical IDs. Retain the number of maximum-net ties. Cost to force a package is null when it cannot fit.

The proposed subset is a control. If it violates a constraint its comparison is unavailable. The next threshold considers other feasible subsets ignoring only the spend ceiling. No threshold means extra budget alone cannot improve modeled net. Benefits are additive assumptions. Use the linked placement workflow for audience limits.

## Worked example

At $1,000 the standalone B and C packages return $1,570 modeled net. Another $100 permits A and B for $1,720. In the linked review B and C conflict on one shared recipient, so the affordable choice changes.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.
