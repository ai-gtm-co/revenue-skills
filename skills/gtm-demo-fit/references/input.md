# Technical demo eligibility inputs

[Original](../examples/input.json) · [Input schema](input.schema.json) · [Revised](../examples/repaired.json)

Each route connects one request to one slot. Supply each pair once, including alternatives. A specialist’s slots may touch but cannot overlap. Use exact skill and region identifiers. Time is in minutes from one common origin, up to one week. The service interval includes its start and excludes its end. A finish exactly at the earlier deadline fits. Negative slack is the shortage in minutes.

A route-free request or a repeated pair makes the route population unverifiable. This step checks one route at a time. Two eligible routes may still compete for one window.

## Worked example

C needs 30 minutes by minute 45. S3 opens at minute 20 and stays open until 60. The customer cutoff leaves just 25 minutes. Moving the opening to 15 creates a feasible finish at 45.

## Coverage

Use opaque, stable, case-sensitive row IDs. Supply an independent list of expected IDs for each table with matching scope, currency and date, a distinct source and a validity date covering the cut. A declared source name cannot prove independence. If an independent list is unavailable, set `complete` to false. Never manufacture it from the export. Dates use YYYY-MM-DD. Money uses integer minor units of one currency. Rates use basis points. Missing fields and unknown columns invalidate the shape.
