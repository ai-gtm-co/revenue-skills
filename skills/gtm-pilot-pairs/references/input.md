# Pilot pairing input

One unit per independent operating cluster. Use an integer pre-period `baseline` on a common, documented scale and `stratum` for a hard block. `max_gap` is the largest acceptable within-pair absolute difference. Mark ineligible units before looking at outcomes. Up to 10,000 units. Resolve shared staff, shared accounts and interference first. One dimension of matching cannot balance unmeasured differences.

The solver sorts within each stratum and chooses between leaving the last unit unmatched and pairing the last two. For any feasible selected subset on the line, adjacent pairing satisfies the same maximum gap and has minimum total absolute distance. Exchanging nested or crossing pairs for adjacent ones never increases distance or maximum gap. This yields a prefix dynamic program for maximum cardinality then minimum total gap. Left and right are deterministic positions, never treatment and control.

## Example files

- [pilot.json](../examples/pilot.json)
