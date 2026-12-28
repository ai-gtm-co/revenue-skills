# Replay three fictional decisions offline

Use Python 3.12 with its standard library. Start in the folder containing
[doctor.py](../doctor.py). With only Revenue Skills you can already run
the [attendance comparison](attendance.md).

~~~sh
python -I -B -S doctor.py attendance
~~~

## Set up from source ZIPs

Get the source archives below or use copies you already have. Save the
Revenue Skills archive alongside its revision for future runs. The main
branch can change. Use the doctor and manifest from the same archive.
After extraction you can disconnect. No Git, installation, credentials or
service connection is needed.

1. Choose an empty parent folder. Inside it create `ai-gtm-co`,
   `samuelgtm` and `MotiveGraph`.
2. Extract each ZIP into its owner's folder. Rename the extracted folder
   to the exact name below, removing `-main` or the commit suffix. Each
   listed file should be directly inside its repository folder. Keep the
   rest of each archive intact.

| Download | Path under the shared parent | Needed for |
| --- | --- | --- |
| [Revenue Skills source](https://github.com/ai-gtm-co/revenue-skills/archive/refs/heads/main.zip) | `ai-gtm-co/revenue-skills/doctor.py` | All doctor commands |
| [CRM Diff a974586](https://github.com/samuelgtm/crm-diff/archive/a974586b378e732b081a86857233e040e953a78a.zip) | `samuelgtm/crm-diff/correction.py` | Seat correction |
| [Approval Graph 9a65acf](https://github.com/MotiveGraph/approval-graph/archive/9a65acf21ad5934e86a001e3be392ef775986964.zip) | `MotiveGraph/approval-graph/consent.py` | Consent |
| [Delivery Recovery 5f46c1a](https://github.com/MotiveGraph/delivery-recovery/archive/5f46c1afb17b6064e2b5b1e614d1fb2ba2d03429.zip) | `MotiveGraph/delivery-recovery/reviewed_flow.py` | Consent |

3. From the shared parent, run these commands separately. Stop on any
   source error. The second command checks all 17 files without running
   examples. The third repeats verification and runs the comparisons.

~~~sh
cd ai-gtm-co/revenue-skills
python -I -B -S doctor.py --check-only
python -I -B -S doctor.py
~~~

For a smaller setup, supply just the rows for one decision and run
`python -I -B -S doctor.py correction` or `python -I -B -S doctor.py consent`.
Each command checks only the files it needs.

## Check the evidence

| One input changes | First run | Second run |
| --- | --- | --- |
| [April spend](../examples/attendance.json) increases from USD 42.50 to USD 52.50 | USD 230.00 per attendee overall | USD 240.00 for the same one attendee. April still has no events and its own cost per attendee is undefined. |
| [Knowledge cutoff](https://github.com/samuelgtm/crm-diff/blob/a974586b378e732b081a86857233e040e953a78a/docs/correction.md) advances one second on April 7 UTC. The effective date stays April 5. | At 14:59:59, HOLD (3), `UNRESOLVED_LINK`, seats withheld | At 15:00:00, REVIEW (0), `STEWARD_LINKED`. The steward links `line-72` to Pier for 21 seats. Hill's 34 stay separate. |
| [Consent](portable.md) changes from `ordinary` to `revoked`. R-17, north to west and map-7 stay fixed. | verified (0), `MATCHED_READBACK`, confirmed ledger, one simulated dispatch and one effect | hold (3), `NO_CONSENT`, zero dispatches and effects. Leave R-17 in north for the branch controller. |

The holds are expected outcomes of individual commands. The doctor
exits 0 when every selected comparison matches, including the refusals.
All runs have `authority=none` and `external_actions=0`. The doctor uses
a temporary copy of verified files and a separate changed ledger. The
simulator starts fresh in memory for each case.

## Fix a failed check

- **CHECK_SOURCES (2)** stops before any workflow runs. Match the printed
  path to the table. Check the owner folder, suffix and any extra nested
  directory. For a missing file or SHA-256 mismatch, extract a clean copy
  of the listed revision in a new folder. Preserve local edits. Even line
  ending changes affect the digest. Keep the original pins.
- **CHECK_REPLAY (2)** means the source check passed but a comparison
  failed. Check `python --version`, temporary directory access and the
  named workflow. Rerun that workflow alone before relying on its evidence.

The [source manifest](../tools/fictional-sources-v1.json) records the
three companion commits and SHA-256 digests of consumed files. Start
with a trusted Revenue Skills source. Offline checks establish byte
matches for these files only. They cannot authenticate an archive or
identify the Git history of an extracted folder. The
[release route lock](../tools/routes.lock.json) serves the separate
[release workflow](release.md) and stays unchanged.

## Ask a coding agent

> From the Revenue Skills source folder, use Python 3.12 and only these
> fictional examples. Run `python -I -B -S doctor.py --check-only`. On
> failure, name the missing or mismatched path and pinned revision and
> stop. Leave the files and pins intact. On success, run
> `python -I -B -S doctor.py`. Report each changed input, both outcomes
> and the evidence that explains the difference. Confirm the attendee
> count, the fixed effective date and the R-17 revision. Show dispatches,
> effects and who owns the refusal. Distinguish each hold from the
> doctor's exit code. Stay offline and leave all external systems alone.
