# Recover a decision after an upgrade

Keep the hub, companion sources, original evidence, controls and receipts together by edition. Preserve a separately trusted digest for **each** of the release manifest and pack index. Use a fresh local directory for each trial. Never rewrite a version field, edit the old packet, merge two install trees or change a lock to bypass a refusal.

## Which reader can reproduce the result?

| Reader | Tested inputs | Observed result and recovery |
| --- | --- | --- |
| Published [v0.4.0](https://github.com/ai-gtm-co/revenue-skills/releases/tag/v0.4.0) | Its ten ZIPs and `decision-replay/1` pairs | All 16 replayed exactly before and after rollback. Use this edition for its original receipts. |
| Original 0.5.0-rc.1 candidate | Candidate hub and nine v0.4.0 companions | All 16 candidate receipts replayed exactly with that reader. Keep the original manifest and its own receipt file. |
| Later source preview also labeled 0.5.0-rc.1 | Same nine pinned companions with the published and original candidate receipt sets | 14 of 16 matched in each set. Both quality receipts differed. The quality route binds the hub edition and entry points into evidence. Restore the original hub and replay both stages under its manifest. |
| Local 0.5.0-rc.2 candidate | Its own manifest, packs and nine v0.4.0 companions | Verify the full receipt set against this edition. Keep the [grouped source drills](release.md#run-the-source-drills-separately) in a separate tree. |
| Current source history | Published `review-route/2` strict terms example, original packet and independent register | `review-route-history/1` replayed the original hold and evidence digest. Keep all three inputs available at their indexed locations. |
| Current source strict pipeline | `close-population/1` from the fictional controlled cut | Population reconciled. CRM and forecast holds remained. Use this source and its matching controls to replay that preview. |
| Each hub and its own packs | Eight roles and eight teams per edition | All 16 regenerated inventories passed in each tree. Both archived sets matched every regenerated file. Recover a changed pack in a fresh directory from the matching hub. |
| Mixed hub decisions | Supplied `revenue-decision/1` from a different edition | Agenda refused in both directions. Run the original edition's `review_queue.py` separately. |
| Unknown schema or edition | Modified copies of indexes, decisions, history, replay receipts and packs | Stop and restore the last known reader and matching files. Keep the unknown artifact separate until a supported migration exists. |

The two historical 0.5.0-rc.1 bundles have different hub revisions and manifests. Their shared edition and pack index cannot distinguish them. Identify each by its independently trusted **full release manifest SHA-256**. Use that bundle's own verifier, agenda reader and replay command. The 0.5.0-rc.2 verifier accepts its own distribution and published v0.4.0 only. For a v0.4.0 decision, open the agenda with the v0.4.0 hub.

Run `python -I -B -S replay.py quality --stage before` and repeat with `--stage after` from the matching hub. Both stages return HOLD (3). Compare the entire output with that stage in `recovery-receipts-v1.json`. Equal totals or states alone cannot establish a match. Isolate a mismatch and restore the original bundle before retrying.

## Rehearse with fictional inputs

Use Python 3.12 from this source tree. The first command exercises a local decision, a refusal and all packs. The second adds tamper tests. Neither needs a distribution.

```sh
python -I -B -S compatibility.py
python -I -B -S checks/check_compatibility.py
```

For a full rehearsal, use Node.js 22.18 as well. Each local distribution directory needs the [release files](release.md), ten product ZIPs, `skill-packs-v1.json` and all 16 pack ZIPs. Replace the uppercase arguments with separately trusted SHA-256 values, first for `release-manifest-v1.json`, then for `skill-packs-v1.json`. Omit the candidate group if you have only the published edition.

```sh
python -I -B -S compatibility.py --published ../published RELEASE_SHA PACKS_SHA --candidate ../candidate RC_SHA RC_PACKS_SHA
python -I -B -S checks/check_compatibility.py --index ../published RELEASE_SHA --index ../candidate RC_SHA
```

Only use reviewed local distributions. A matching checksum alone cannot establish trust. The command verifies `gtm-release/1`, product and receipt digests, companion revisions, runtime and fixed command metadata. It checks the separate `skill-packs/1` roster and regenerates packs with the matching CLI. It runs code from verified product copies using fixed arguments. No command text from an index is executed. For a data-only inspection use [verify_release.py](../tools/verify_release.py).

1. Verify a fresh copy of the old installation, including original holds and unverified outcomes. Retain a file inventory and the original receipts.
2. Stage the candidate in a separate directory. Try the source history reader only on the retained fictional route. Inspect every difference in the matrix. A changed receipt requires a new review under its new edition.
3. Restore the original directory as a unit. Check its entire file inventory, reopen the supplied decision and replay the 16 original receipts. Compare every result with the pinned JSON and expected exit code. The rehearsal does this switch only in temporary storage. Without a candidate it switches the generated pack and decision workspace to the preview and back.
4. A successful full rehearsal returns 0 with `rollback.unchanged` true. An unexpected failure returns 4. Preserve the old installation and follow the reported recovery step. None of these checks grants authority to act.

The earlier 0.5.0-rc.1 rehearsal took 188.6 seconds on Windows AMD64 with 24 logical CPUs, Python 3.12.10 and Node.js 22.18.0. It rechecked 30 original files in each distribution. The separate checksum lists were outside that count. All 60 matched. The simulation covers fictional artifacts and a directory switch on a single machine. It does not test crash durability or a live upgrade.

## Repeat the CRM route benchmark

Use the nine verified companion folders extracted side by side under a separate parent. Leave the installed trees intact. Run from this source preview. The route checker rejects local companion edits.

```sh
python -I -B -S scale.py --tools-dir ../companions
python -I -B -S scale.py --tools-dir ../companions --size 10000
python -I -B -S scale.py --tools-dir ../companions --size 100000
```

The benchmark extends the fictional CRM source and staged deals on the two routes consuming those exports. Quality retains its independent small checks. Strict pipeline also extends Weekly Close, verifies all three canonical ID sets, counts and EUR balances, and keeps the independent forecast example. The other four connected routes and two standalone repairs have different inputs and run at fixture size in the compatibility rehearsal.

| Deals per CRM export | Quality review seconds | Strict pipeline review seconds | Whole run seconds | Parent peak MiB |
| ---: | ---: | ---: | ---: | ---: |
| 1,000 | 2.039 | 2.633 | 6.335 | 96.3 |
| 10,000 | 2.993 | 5.613 | 9.713 | 109.8 |
| 100,000 | 12.768 | 34.482 | 48.728 | 366.9 |

One process per size on the configuration above. Total wall time includes fixture preparation and cleanup. Peak working set covers the parent only and excludes child agents. All six route reviews preserved HOLD, and the three linked populations reconciled at every size. Exit 0 means the checks passed. An unverified run exits 4. Use 10,000 as the tested target for this narrow layout. The 100,000-row run is a stretch observation. The hub still limits each input file to 8 MiB and the route capture to 128 MiB. Wider records can reach these limits much sooner.

The [CRM comparison](https://github.com/samuelgtm/crm-diff/blob/main/docs/scale.md) and [approval replay](https://github.com/MotiveGraph/approval-graph/blob/main/docs/scale.md) have separate recipes and limits. No additional storage service or index is required.
