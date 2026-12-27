"""Drive both real interfaces with identical fictional requests."""
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import portable
from workflows.tool_stdio import LIMIT, encode, serve

INIT = dict(jsonrpc="2.0", id="start", method="initialize",
            params=dict(protocolVersion="2025-06-18", capabilities={}, clientInfo=dict(name="test", version="1")))
READY = dict(jsonrpc="2.0", method="notifications/initialized")
LIST = dict(jsonrpc="2.0", id=1, method="tools/list")


def cli(*args, data=b"", code=0):
    command = [sys.executable, "-I", "-B", "-S", str(ROOT / "portable.py"), *args]
    run = subprocess.run(command, input=data, capture_output=True, cwd=work, timeout=20)
    assert run.returncode == code and not run.stderr, run
    assert b"DO_NOT_ECHO" not in run.stdout and b"desk-runner" not in run.stdout
    assert b"request_sha256" not in run.stdout and b"fictional-west" not in run.stdout
    return run.stdout


def rpc(messages):
    wire = b"".join((m if isinstance(m, bytes) else encode(m)) + b"\n" for m in messages)
    result = cli("stdio", data=wire)
    assert all(len(line) <= LIMIT for line in result.splitlines(keepends=True))
    return [json.loads(line) for line in result.splitlines()]


def request(i, name, args):
    return dict(jsonrpc="2.0", id=i, method="tools/call", params=dict(name=name, arguments=args))


def parity():
    listing = json.loads(cli("list"))
    rows = listing["tools"]
    assert [t["name"] for t in rows] == ["evidence_lookup", "explain", "compare", "simulate"]
    # Independent end states and counts. A single effect need not imply verification.
    expected = {
        "ordinary": ("MATCHED_READBACK", 1, 1), "retry": ("MATCHED_READBACK", 1, 2),
        "exhausted": ("RETRY_LIMIT", 0, 2), "missing": ("MISSING_EVIDENCE", 0, 0),
        "revoked": ("NO_CONSENT", 0, 0), "stale": ("STALE_EVIDENCE", 0, 0),
        "interrupted": ("CHECK_PROVIDER", 0, 1), "uncertain": ("CHECK_PROVIDER", 1, 1),
        "revoked-after-effect": ("NO_CONSENT", 1, 1),
    }
    calls = []
    for row in rows:
        schema = row["inputSchema"]
        assert schema["additionalProperties"] is False and row["annotations"]["readOnlyHint"]
        assert set(schema["required"]) == set(schema["properties"])
        assert set(schema["properties"]["case"]["enum"]) == set(expected)
        for case in expected:
            args = dict(case=case)
            if row["name"] == "compare":
                args["baseline"] = "ordinary"
            calls.append(request(len(calls) + 2, row["name"], args))
    valid_count = len(calls)
    for name, args in [("shell", {}), ("simulate", {}), ("explain", []),
                       ("compare", {"case": "ordinary"}), ("simulate", {"case": True}),
                       ("simulate", {"case": ["ordinary"]}), ("simulate", {"case": "https://DO_NOT_ECHO"}),
                       ("evidence_lookup", {"case": "../../DO_NOT_ECHO"}),
                       ("compare", {"case": "retry", "baseline": "C:/DO_NOT_ECHO"}),
                       ("simulate", {"case": "ordinary", "path": "DO_NOT_ECHO"})]:
        calls.append(request(len(calls) + 2, name, args))
    init, inventory, *answers = rpc([INIT, READY, LIST, *calls])
    assert init["result"]["protocolVersion"] == "2025-06-18"
    assert init["result"]["capabilities"] == {"tools": {"listChanged": False}}
    assert inventory["result"] == listing and len(answers) == len(calls)
    for index, (message, response) in enumerate(zip(calls, answers)):
        params = message["params"]
        assert response["id"] == message["id"]
        if index >= valid_count:
            assert response["error"]["code"] == -32602
            report = response["error"]["data"]
            assert report["refused"] and not report["facts"]
            code = 2
        else:
            answer = response["result"]
            report = answer["structuredContent"]
            assert json.loads(answer["content"][0]["text"]) == report
            case = params["arguments"]["case"]
            reason, effects, dispatches = expected[case]
            if params["name"] == "simulate":
                assert (report["facts"]["effects"], report["facts"]["dispatches"]) == (effects, dispatches)
            elif case not in ("stale", "missing", "revoked"):
                reason = "MATCH"
            held = reason not in ("MATCH", "MATCHED_READBACK")
            assert answer["isError"] is report["refused"] is held and report["reason"] == reason
            owner = "integration-owner" if dispatches else "branch-controller"
            assert report["next_owner"] == (owner if held else None)
            assert report["facts"]["deal"] == "R-17" and report["facts"]["case"] == case
            assert report["authority"] == "none" and not report["external_actions"]
            code = 3 if held else 0
        other = json.loads(cli("call", params["name"], data=encode(params["arguments"]), code=code))
        assert other == report


def protocol():
    messages = [
        LIST, dict(INIT, params={}), dict(INIT, params=dict(INIT["params"], protocolVersion="unsupported")),
        LIST, READY, INIT, dict(LIST, id=False), dict(LIST, id=None), dict(LIST, method="system/shell"),
        dict(LIST, params={"cursor": "DO_NOT_ECHO"}), dict(LIST, method="ping"),
        dict(READY, method="notifications/cancelled"), [], b'{"id":1,"id":2}', b'{"n":NaN}',
        b"\xff", b"[" * 1500, b"X" * (LIMIT * 3), dict(LIST, method="ping", id="last"),
    ]
    responses = rpc(messages)
    assert [r.get("error", {}).get("code") for r in responses] == [
        -32002, -32602, None, -32002, -32600, -32600, -32600, -32601, -32602, None,
        -32600, -32700, -32700, -32700, -32700, -32600, None]
    assert responses[2]["result"]["protocolVersion"] == "2025-06-18"
    assert responses[-1] == dict(jsonrpc="2.0", id="last", result={})
    for bad in (b'{"case":"ordinary","case":"stale"}', b"X" * (LIMIT + 1), b"null"):
        assert json.loads(cli("call", "simulate", data=bad, code=2))["reason"] == "INVALID_ARGUMENTS"
    oversized = portable.Tool("test", ("case",), lambda case: dict(value="X" * 2049))
    with patch.dict(portable.TOOLS, simulate=oversized):
        assert portable.call("simulate", {"case": "ordinary"})["reason"] == "RESULT_LIMIT"
    writer = BytesIO()
    serve(BytesIO(b"\n".join(map(encode, [INIT, READY, LIST]))), writer,
          lambda: {"too_big": "X" * LIMIT}, portable.call, portable.invalid)
    assert json.loads(writer.getvalue().splitlines()[-1])["error"]["code"] == -32603


def sources_and_experiment():
    with patch.object(portable.flow, "SOURCE", work / "DO_NOT_ECHO"):
        assert portable.call("simulate", {"case": "ordinary"}) == portable.invalid("CHECK_EVIDENCE")
    report = json.loads(cli("experiment"))
    assert report["calls"] == dict(fixed=9, planner=18, reviewer=25)
    assert report["recommendation"] == "KEEP_FIXED" and len(report["runs"]) == 27
    for row in report["runs"]:
        assert bool(row["review"]) == (row["mode"] == "reviewer" and row["refused"])
        if row["review"]:
            assert row["review"]["owner"] == row["next_owner"] and row["calls"][-1] == "compare"
        assert set(row["calls"]) <= set(portable.TOOLS)


def read_only():
    # Audit the actual adapter path. SQLite opens are invisible to Python's open event.
    events = []
    active = True

    def observe(name, args):
        if not active:
            return
        if name == "open":
            if args[2] & (os.O_CREAT | os.O_TRUNC | os.O_WRONLY | os.O_RDWR):
                events.append(name)
        elif name == "sqlite3.connect":
            events.append(args[0])
        elif name in ("subprocess.Popen", "os.system", "socket.connect", "os.mkdir", "os.remove"):
            events.append(name)

    sys.addaudithook(observe)
    messages = [INIT, READY, request(2, "simulate", dict(case="retry"))]
    writer = BytesIO()
    serve(BytesIO(b"\n".join(map(encode, messages))), writer, portable.discover,
          portable.call, portable.invalid)
    active = False
    assert events == [":memory:", ":memory:"], events
    assert json.loads(writer.getvalue().splitlines()[-1])["result"]["structuredContent"]["state"] == "verified"


if __name__ == "__main__":
    with TemporaryDirectory() as temporary:
        work = Path(temporary).resolve()
        protocol()
        parity()
        sources_and_experiment()
        read_only()
        assert not list(work.iterdir())
    print("Portable tools passed | 36 decisions, 10 refusals, framing, bounds, 27 experiment runs")
