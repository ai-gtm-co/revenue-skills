# Verify the tools behind a decision

The **local 0.5.0-rc.2 candidate** pairs Revenue Skills and its packs with nine unchanged v0.4.0 companions. The hub version applies to the manifest and receipt collection. Candidate URLs are prospective. **v0.4.0 remains the published release.** Its original schema and separately trusted manifest digest still work with this verifier.

Two older bundles shared the label `0.5.0-rc.1`. This verifier refuses both. Select the [matching historical reader](migration.md#which-reader-can-reproduce-the-result) by the full manifest digest. Keep each bundle in a separate directory.

For [route comparisons](routes.md#compare-two-saved-reviews), keep the original packets and registers with the matching tool versions. Replay older reviews with their original tools. Create fresh receipts for a comparison if an entry point or edition changed. Never edit an old receipt to make it match.

Use the [versioned distribution](https://github.com/ai-gtm-co/revenue-skills/releases/tag/v0.4.0) for offline work. The Revenue Skills ZIP includes all 121 skill folders, the CLI, CRM import tools, seller workspace, offline desk, local examples and operating guides. Extract the entire ZIP. Run commands from the folder that contains `gtm.py`. The core needs Python 3.12. Some specialist examples use Node.js 22.18.

## Start without companion repositories

```sh
python -I -B -S ops.py triage examples/workspace/opportunities.csv --as-of 2026-12-01
python -I -B -S replay.py slot-release --stage before --brief
python -I -B -S replay.py slot-release --stage after --brief
```

The first two reviews exit 3. The last exits 0 after a matching release frees one hold. The booking stays protected. Review the example with its decision owner before applying the method to your own data.

The [eight paired examples](routes.md#replay-a-single-repair) include six that use other tools. Extract each required specialist ZIP into the **same parent** as `revenue-skills`. Keep its original folder name. Do not place private inputs, generated reports or temporary files inside a tool folder. The route checker verifies the complete companion content. The [installer](../setup_routes.py) is an optional online alternative for acquiring the same versions.

## Verify a release without executing it

Store the separately trusted SHA-256 of `release-manifest-v1.json` with the release revision. A checksum downloaded beside a file can detect damage. On its own it cannot authenticate the publisher.

Copy the index, [schema](release-manifest-v1.schema.json) and `recovery-receipts-v1.json` into a private download folder. Use the verifier from a trusted copy of this edition. Replace the final argument with your pinned digest.

```sh
python -I -B -S tools/verify_release.py ../downloads --index-only --sha256 PINNED_DIGEST
python -I -B -S tools/verify_release.py ../downloads --sha256 PINNED_DIGEST
```

The first command checks the index, schema, source and companion references, paired evidence and exit states. The second also expects all ten product ZIPs in that folder. It reads the members without extracting them. It checks bytes, file lists, notices, entry points, command metadata and example decisions. An inconsistent input exits 2. Neither command opens a URL, invokes a shell or executes the displayed commands.

## Use the index from another application

1. Verify the independently pinned digest before reading a record. Require `gtm-release/1` and validate its [closed schema](release-manifest-v1.schema.json).
2. Use `products[].repository` as the lookup key. Show the immutable guide, release ZIP, runtime and reuse conditions. `argv` is the standalone decision example. `agent_argv` also needs Python 3.12 and, for a Node implementation, the stated Node runtime. A successful review does not approve an action.
3. Each pair points into one hashed fictional receipt file. Resolve the fragment as a JSON Pointer after decoding that file. Keep the same task key while comparing evidence, the focused result and the entire route. An unresolved independent decision can keep the route on HOLD. `requires` lists the needed companion repositories.
4. Render the requested command as inert text. Never join arguments into a shell command. A website displaying examples needs no tool execution, account credentials or CRM data.
5. Stop on unknown versions, changed pins, missing authority fields or broken evidence links. Keep the last verified release available. The separate `skill-packs-v1.json` lists eight team and eight role downloads. Verify their ZIP digests and the inventory in each `pack.json` before installing.

## Run the source drills separately

Use the separate owner-grouped source preview with Python 3.12. Neither drill ships in the pinned v0.4.0 companions. Leave the release installation and its lock intact. Run from the parent of `ai-gtm-co` and `MotiveGraph`.

```sh
python -I -B -S ai-gtm-co/weekly-close/takeover.py --briefing
python -I -B -S MotiveGraph/approval-graph/reviewer_pack.py --delivery-dir MotiveGraph/delivery-recovery
```

The [Weekly Close takeover](https://github.com/ai-gtm-co/weekly-close/blob/ee4f1507cb79a2273a6c41f04453f0c4336f8eb8/docs/takeover.md) starts with a missing page and carries open decisions through the last two closes. Keep the combined briefing private. The [Approval Graph reviewer pack](https://github.com/MotiveGraph/approval-graph/blob/eff2973206a14f17ce846d0908a8f72ff071dbb7/docs/reviewer-pack.md) tests a withdrawn grant and a lost response. A possible prior effect still needs reconciliation. Both exercises use fictional records and confer no authority to act.

## Rebuild from source

For owner-grouped checkouts, run `python -I -B -S tools/build_release.py ../../../new-distribution --by-owner`. Choose a fresh destination. The builder checks all six route comparisons against extracted files and rejects incorrect product editions. The single-product archive check works without companions.

For maintainers, `python -I -B -S tools/check_archive.py` checks a clean Git archive. Inside an extracted package the same command checks the supplied files. It runs the published example, its documented changed-input case and targeted engine checks. The [workflow guide](routes.md) explains how to read HOLD and UNVERIFIED.

To assemble a new local distribution, place ten clean Git checkouts side by side. Verify the [pinned specialist revisions](../tools/routes.lock.json) first. Use Python 3.12, Node.js 22.18 and Git. Run `python -I -B -S tools/build_release.py ../new-distribution` in Revenue Skills. The build uses reviewed local code, replays both sides of every repair in JSON and text, runs the changed-input checks and verifies the packages before making the destination available. It has no publication step.
