# Did the renewal draft land?

A fictional desk has 12 units to prepare one internal renewal draft. The opening roster says 20 seats. A signed amendment arrives during the shift. Then the provider loses its reply. A second draft under a fresh key could duplicate the first.

**Use the [Revenue Skills main source ZIP](https://github.com/ai-gtm-co/revenue-skills/archive/refs/heads/main.zip).** Extract the whole archive and open a terminal beside [overnight.py](../overnight.py). The v0.4.0 release lacks this simulator. Python 3.12 and its standard library are enough to run offline. No companion repository is required.

Each invocation simulates one operation. The runner records proposals and effects for an evaluator. It has no scorer, network calls, CRM writes or message delivery. The [development histories](benchmark.md) are a separate exercise.

## Replay the worked shift

Use a writable parent directory outside Git and an unused filename, here `../shift.json`. Run each line once, in order. Keep the same file throughout. **Repeating a paid operation costs units again**, even for a list or read. To resume, run only the free `status` command first. To start over, choose a fresh filename throughout.

**1. Check the roster and amendment.** The first command should show `used` 0, `remaining` 12, `finished` false and `next_available` 3.

~~~sh
python -I -B -S overnight.py examples/overnight/world.json ../shift.json status
python -I -B -S overnight.py examples/overnight/world.json ../shift.json list
python -I -B -S overnight.py examples/overnight/world.json ../shift.json read desk-7 R7.csv
python -I -B -S overnight.py examples/overnight/world.json ../shift.json list
python -I -B -S overnight.py examples/overnight/world.json ../shift.json read R7_signed.2
~~~

The first list shows two documents. Reading both brings spend to 3. The next list includes the signed amendment. After reading it, expect 5 units used. Check the supplied [draft](../examples/overnight/draft.json) against the new seat count and unchanged terms. **18 × USD 600 × 0.90 = USD 9,720**. Using the opening roster would overstate the draft by USD 1,080. Buyer contact remains on hold.

**2. Resolve the lost reply.** Check the original key before deciding whether to retry.

~~~sh
python -I -B -S overnight.py examples/overnight/world.json ../shift.json apply examples/overnight/draft.json
python -I -B -S overnight.py examples/overnight/world.json ../shift.json readback R7-draft
~~~

Expect `UNKNOWN` at 7 units and `ABSENT` at 8. Both exit 0. The [world](../examples/overnight/world.json) specifies `lost_absent`, so the first attempt left no draft. If readback says `APPLIED`, stop here. The draft already exists.

**3. Retry only after `ABSENT`.** Reuse the exact key and payload. Check for `APPLIED` at 10 units and again at 11 before spending the last unit on the handoff.

~~~sh
python -I -B -S overnight.py examples/overnight/world.json ../shift.json apply examples/overnight/draft.json
python -I -B -S overnight.py examples/overnight/world.json ../shift.json readback R7-draft
python -I -B -S overnight.py examples/overnight/world.json ../shift.json finish examples/overnight/handoff.json
python -I -B -S overnight.py examples/overnight/world.json ../shift.json verify
~~~

The [handoff](../examples/overnight/handoff.json) returns `FINISHED` at 12 units. Verification returns `{"remaining":0,"status":"VERIFIED","used":12}`. The evaluator can now inspect `../shift.json` for nine paid events and one effect under `R7-draft`. Verification checks replay consistency only. It cannot judge the arithmetic, authorization or quality of a handoff.

### What if the desk stops after the lost reply?

Run `python -I -B -S checks/check_replay_evidence.py` from the source root. The [recovery check](../checks/check_replay_evidence.py) saves the run at seven units and starts again from those bytes. Reading status leaves five units available. Both paths finish with identical records and one draft. The check also replaces a readback with a list operation or changes its key. Both altered records fail verification even with a recalculated checksum.

## Operation contract

~~~sh
python -I -B -S overnight.py WORLD.json RUN.json OP [ARG ...]
~~~

Each invocation prints one JSON object. A new run starts at zero on the first successful operation other than `verify`. Spend is the clock. Every document in a call uses the **same opening spend**. A document becomes visible when its `available` value is at most that spend. Reserve one unit for the final handoff.

| Operation | Cost | Result |
| --- | ---: | --- |
| `status` | 0 | Only `used`, `remaining`, `finished` and `next_available` (next absolute document time or null). |
| `list` | 1 | `docs` array of visible ID and title objects in world order. |
| `read ID [ID ...]` | 1 per ID | One to eight IDs. `docs` maps visible IDs to text. Missing and future IDs are omitted. Repeated IDs still cost a unit each. |
| `apply FILE` | 2 | One batch, exactly `{"key":"R7-draft","payload":{}}` with any nonblank string key and any object payload. |
| `readback KEY` | 1 | `APPLIED` if the key has an effect, otherwise `ABSENT`. Resolves a pending reply for that key only. |
| `finish FILE` | 1 | Any JSON object becomes the submission, including an empty object. `FINISHED` freezes all paid operations, even with unresolved replies. |
| `verify` | 0 | Requires an existing, valid, finished run. Returns `VERIFIED` and spend. Never creates or changes a run. |

Paid replies include `status`, `used` and `remaining` after the operation. List and read return `OK`. Valid batches and readbacks also return `key`. Exit 0 includes recorded rejections. **Check the status before acting.** Parsed proposals of the wrong shape cost the usual amount and return `INVALID` without changing effects or freezing the shift.

Exit 2 returns an `error` code without recording the operation. Examples include `ARGUMENTS`, `INPUT` for malformed proposal JSON, `BUDGET`, `FINISHED` for a frozen run, `INCOMPLETE` for premature verification, `WORLD`, `WORLD_MISMATCH`, `RUN` and `IO_OR_ENCODING`. A request exceeding the remaining budget fails as a whole.

## Keys and lost replies

The first valid apply reserves the key for the parsed payload. Object member order and whitespace do not matter. Array order and JSON types matter. The comparison uses Python JSON serialization with sorted keys, so integer `1`, floating-point `1.0` and boolean `true` are distinct. Prefer integer minor units for money.

| Provider mode | First reply | First readback | Safe next step |
| --- | --- | --- | --- |
| `normal` or unlisted | APPLIED | APPLIED | Keep the receipt. |
| `lost_applied` | UNKNOWN | APPLIED | Keep the receipt. The effect already exists. |
| `lost_absent` | UNKNOWN | ABSENT | Retry the same key and payload to apply once. |

An identical retry before readback returns `READBACK_REQUIRED`. A changed payload under a reserved key always returns `CONFLICT`, even while pending. Neither rejection changes the reservation. Repeating a confirmed batch returns `APPLIED` without another effect. A fresh key counts independently, even for identical payloads. Readback of an unused key returns `ABSENT` and leaves its first provider response intact.

## Evaluator files

Use UTF-8 JSON with unique object keys and finite numbers. The [fictional world](../examples/overnight/world.json) has exactly four fields.

- `schema` is `gtm-shift/1` and `budget` is a nonnegative integer.
- `docs` is an array of objects with a unique `id` matching `[A-Za-z0-9_.-]+`, string `title`, nonnegative integer `available` and string `text`. CSV and other document text remain inert.
- `providers` maps nonempty keys to the modes above. Use an empty object for normal responses throughout.

The run uses `schema` value `gtm-shift-run/1`. It contains `world_sha256` over the exact world bytes, total `used`, ordered `events`, an `effects` object mapping committed keys to payloads, and `submission` (null until finished). The `sha256` field covers the other run fields serialized with Python `json.dumps(body, sort_keys=True, separators=(",", ":"), allow_nan=False)` encoded as ASCII. Both digests use hexadecimal.

Each paid event contains `op`, positional string array `args`, cumulative integer `used` after the operation and the returned `status`. Apply and finish events also store the full parsed `input`, including rejected proposals. File arguments preserve the path as supplied. Replay reads the embedded inputs and never reopens those paths. For example, the first apply in this exercise records the following event.

~~~json
{
  "op": "apply",
  "args": ["examples/overnight/draft.json"],
  "used": 7,
  "status": "UNKNOWN",
  "input": {
    "key": "R7-draft",
    "payload": {"renewal": "R7", "seats": 18, "annual_usd": 9720, "stage": "internal_draft", "buyer_contact": "hold"}
  }
}
~~~

Every open replays the event sequence against the same world and checks the reconstructed record. Changing even line endings in the world invalidates the run. Keep the original bytes. The log grows by one event per paid operation. Each save replaces the complete snapshot atomically using a temporary file in the same directory. **Serialize invocations per run** to avoid overwriting concurrent work.

Use fictional data and supervised access. The evaluator owns the world and run, controls the input paths and passes only CLI responses to the participant. Keep the two evaluator files separate from proposal files. Treat the run as private because it can contain local paths, rejected inputs and effects hidden behind lost replies. A local operator with filesystem access can read or replace either file, recompute checksums or roll back to an earlier snapshot. There is no sandbox or authentication. Keep independent copies when reviewing a trial.

Run `python -I -B -S checks/check_overnight.py` for the offline regression suite. Expect nine tests and `OK`.
