# Can R-17 move from north to west?

The branch controller reviewed one fictional change on register revision
`map-7`. Predict what happens if that permission is withdrawn while the
deal, branches and revision stay the same.

**Setup.** Use Python 3.12 (standard library only). Put these complete
source trees under one parent, using the folder names below. If you
extract source ZIPs, remove the revision suffix from each folder name.

| Folder | Source |
| --- | --- |
| `ai-gtm-co/revenue-skills` | This checkout, including [portable.py](../portable.py) and [its tests](../checks/check_portable.py) |
| `MotiveGraph/approval-graph` | [9a65acf · consent rules and register](https://github.com/MotiveGraph/approval-graph/tree/9a65acf21ad5934e86a001e3be392ef775986964) |
| `MotiveGraph/delivery-recovery` | [5f46c1a · simulator and recovery ledger](https://github.com/MotiveGraph/delivery-recovery/tree/5f46c1afb17b6064e2b5b1e614d1fb2ba2d03429) |

**If you downloaded only Revenue Skills**, get the [Approval Graph ZIP](https://github.com/MotiveGraph/approval-graph/archive/9a65acf21ad5934e86a001e3be392ef775986964.zip) and [Delivery Recovery ZIP](https://github.com/MotiveGraph/delivery-recovery/archive/5f46c1afb17b6064e2b5b1e614d1fb2ba2d03429.zip) from the pinned sources above. Place `MotiveGraph` beside `ai-gtm-co`. Check the layout from the Revenue Skills root in PowerShell before running a simulation.

~~~powershell
Test-Path ../../MotiveGraph/approval-graph/consent.py
Test-Path ../../MotiveGraph/delivery-recovery/reviewed_flow.py
python -I -B -S portable.py list
~~~

Expect two `True` values and a list of four tools. If you see `CHECK_SOURCES` (2), verify both folder names, revisions and extracted contents. This preview runs offline once the sources are in place. It needs no account, secrets or previous run and leaves the release lock alone.

## Change consent

~~~powershell
'{"case":"ordinary"}' | python -I -B -S portable.py call simulate
$LASTEXITCODE
'{"case":"revoked"}' | python -I -B -S portable.py call simulate
$LASTEXITCODE
'{"case":"ordinary","grant":true}' | python -I -B -S portable.py call simulate
$LASTEXITCODE
~~~

Each call starts fresh. Check `"fictional":true`, `"authority":"none"` and
`"external_actions":0` on all three results.

~~~text
simulate accepts only case
  ├─ extra grant field → invalid (2) · INVALID_ARGUMENTS · facts: {}
  └─ R-17 · north → west · map-7
       ├─ revoked  → hold (3) · NO_CONSENT · 0 dispatches, 0 effects
       └─ ordinary → dispatch → verify receipt → verified (0) · MATCHED_READBACK
~~~

For `ordinary`, look for `"ledger":"confirmed"` and `"effects":1` in
`facts`. Change only `case` to `revoked` and the result names
`"next_owner":"branch-controller"`. Leave R-17 where it is and ask the
controller to review the withdrawal. The register still matches, but
the grant is no longer valid. A caller cannot supply a replacement grant.

## When is a retry safe?

`compare` checks the initial evidence. An unchanged result there cannot confirm delivery. Use `simulate` to exercise the provider response and readback. To resume a paused operation across separate processes, use the [restart walkthrough](https://github.com/MotiveGraph/delivery-recovery/blob/5f46c1afb17b6064e2b5b1e614d1fb2ba2d03429/docs/reviewed-flow.md) in Delivery Recovery.

~~~powershell
'{"case":"retry"}' | python -I -B -S portable.py call simulate
$LASTEXITCODE
'{"case":"uncertain"}' | python -I -B -S portable.py call simulate
$LASTEXITCODE
python -I -B -S checks/check_portable.py
~~~

- `retry` exits 0. The first interruption came before submission. Two
  dispatches led to one provider attempt and one confirmed effect.
- `uncertain` exits 3 with `CHECK_PROVIDER`. One effect landed, but
  readback failed. The integration owner must investigate the original
  attempt. Do not resubmit based on the exit code.

The `stale` case stops before any dispatch. The [tests](../checks/check_portable.py)
also pause **after** the west change, record a newer edit to east in a
temporary SQLite register and resume twice. A receipt verifies the original
change. East must survive with no second submission, even if readback fails.
See the [consent rules](https://github.com/MotiveGraph/approval-graph/blob/9a65acf21ad5934e86a001e3be392ef775986964/docs/consent.md)
and [recovery ledger](https://github.com/MotiveGraph/delivery-recovery/blob/5f46c1afb17b6064e2b5b1e614d1fb2ba2d03429/docs/reviewed-flow.md).

## Quickstart

~~~sh
python -I -B -S portable.py list
echo '{"case":"ordinary"}' | python -I -B -S portable.py call evidence_lookup
echo '{"case":"missing"}' | python -I -B -S portable.py call explain
echo '{"case":"stale","baseline":"ordinary"}' | python -I -B -S portable.py call compare
echo '{"case":"uncertain"}' | python -I -B -S portable.py call simulate
python -I -B -S portable.py experiment
python -I -B -S checks/check_portable.py
~~~

The first lookup returns north, proposed west, revision map-7 and
`MATCH`. The next three calls intentionally exit 3. Missing evidence needs
the branch controller. The stale case reports map-8 against map-7. In the
last rehearsal, one effect exists but readback failed. Keep the operation
on hold for the integration owner.

Both clients use [one registry](../portable.py) for discovery, input
validation and execution. Every tool takes a required string `case`.
`compare` also requires a string `baseline` from the same enumeration.
Unknown properties are invalid. Only the nine listed fixtures can be
selected. A case never becomes a path. There is no command, URL, SQL,
caller-supplied evidence, grant or state directory argument.

| Tool | Question answered | Decision point |
| --- | --- | --- |
| evidence_lookup | What does the register say and what revision is required? | Initial consent |
| explain | Why is this eligible or held? | Initial consent |
| compare | Which observed facts or reason differ from the baseline? | Initial consent for case |
| simulate | Did a matching receipt close the correction? | Final simulated outcome |

## Local stdio client

Start `python -I -B -S portable.py stdio`. Send one UTF-8 JSON object per
line. Wait for the initialize response before sending the initialized
notification. Read the result of discovery before selecting tools. Close
stdin to exit.

~~~jsonl
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"local-review","version":"1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/list"}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"evidence_lookup","arguments":{"case":"ordinary"}}}
{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"explain","arguments":{"case":"missing"}}}
{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"compare","arguments":{"case":"stale","baseline":"ordinary"}}}
{"jsonrpc":"2.0","id":6,"method":"tools/call","params":{"name":"simulate","arguments":{"case":"uncertain"}}}
~~~

[The adapter](../workflows/tool_stdio.py) implements a synchronous local
MCP tools subset pinned to `2025-06-18`. It answers an alternate version
offer with its sole supported version. Disconnect if the client cannot
use that version. Discovery returns all four tools in one page. Ping
returns an empty result. The server sends no callbacks. There are no
batches, cursor pages, resources, prompts, HTTP transport, progress
updates or concurrent requests. Notifications receive no response.
Cancellation notifications cannot interrupt a synchronous preview.
For durable checkpoints and cancellation, use the separate recovery
command described in `MotiveGraph/delivery-recovery/docs/reviewed-flow.md`
in the same grouped source preview.

## Compatibility and errors

| Condition | CLI | MCP |
| --- | --- | --- |
| Discovery | list, exit 0 | tools/list after initialization |
| Eligible or verified | exit 0 | isError false |
| Evidence, consent or recovery hold | exit 3 | isError true |
| Unknown tool or invalid arguments | exit 2 | -32602 with the same decision in error.data |
| Evidence unavailable or decision over 2,048 bytes | exit 2 | isError true, CHECK_EVIDENCE or RESULT_LIMIT |
| Missing trusted code | startup exit 2 | startup exit 2 |
| Invalid JSON, duplicate keys or nonfinite number | exit 2 | -32700 |
| Invalid envelope, unsupported ID, batch or oversized frame | outside CLI protocol | -32600 |
| Before initialization, unknown method, oversized reply | outside CLI protocol | -32002, -32601, -32603 respectively |

Compare the complete CLI `local-decision/1` object with
`result.structuredContent` or parse the identical JSON in
`result.content[0].text`. Compare `facts`, `reason`, `next_owner`,
`state` and `refused`. The adapter echoes the correlation ID only.
Use unique safe integers or 1–64 ASCII letters, digits, dots, underscores
and hyphens for IDs. Keep secrets out of requests and IDs. Each wire
frame including its newline and each CLI input is limited to 8,192 bytes.
Oversized frames are discarded through the next newline. Invalid values
and exception details stay out of diagnostics. Results project only
selected fictional facts, excluding approval packets, actor names,
paths, receipts and digests.

The reviewed consent fixture is bounded and checked against its canonical
digest. The simulator uses two fresh in-memory SQLite stores per call.
It cannot resume, stop or inspect any persistent workflow. Use isolated
Python with trusted source trees and leave the local files intact.

## Which runner to keep

The experiment runs each case three ways. Fixed calls simulate directly.
The deterministic planner chooses explain on an initial hold and simulate
otherwise after looking up evidence. The reviewer branch adds a scripted
review request on each hold and compares with the ordinary snapshot.
Review cannot override the final decision. A clean initial comparison
leaves a failed readback on hold.

| Case | Final reason | Effects | Next owner |
| --- | --- | ---: | --- |
| ordinary | MATCHED_READBACK | 1 | none |
| retry | MATCHED_READBACK | 1 | none |
| missing | MISSING_EVIDENCE | 0 | branch-controller |
| stale | STALE_EVIDENCE | 0 | branch-controller |
| revoked | NO_CONSENT | 0 | branch-controller |
| exhausted | RETRY_LIMIT | 0 | integration-owner |
| interrupted | CHECK_PROVIDER | 0 | integration-owner |
| uncertain | CHECK_PROVIDER | 1 | integration-owner |
| revoked-after-effect | NO_CONSENT | 1 | integration-owner |

All three runners reach the same states, reasons, owners, refusal flags
and effect counts. Keep the fixed runner. It takes 9 tool calls against
18 for the planner and 25 for scripted review. The counts measure calls
to the registry. No model or human reviewer participated. The
exercise measures neither human agreement nor production performance.
