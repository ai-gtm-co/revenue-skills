# Buying group coverage input

Use this one-to-one model only when the supplied governance policy requires a distinct person for every listed responsibility. Split dual-capacity roles or model a different rule if delegation is allowed. Use pseudonymous stable IDs and an evidence pointer for each verified mandate. `state` is `verified`, `unknown` or `revoked`. A mandate is usable on or after `valid` and strictly before `until`. Each person-role pair has one current declaration. Resolve revisions upstream. Cap one review at 14 responsibilities and 500 declarations.

An obstruction is an inclusion-minimal set of roles with fewer distinct eligible people than roles. A complete matching shows sufficient coverage under those assumptions, without proving a willingness to sign. The script also removes each eligible person in turn and re-solves the maximum matching. `critical` means fewer roles can be covered after removal.

## Example files

- [committee.json](../examples/committee.json)
