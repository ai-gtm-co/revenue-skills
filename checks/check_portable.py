"""Drive both real interfaces with identical fictional requests."""
from contextlib import closing
from io import BytesIO
import json
import os
from pathlib import Path
import sqlite3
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
    # Final reason, effects, dispatches and actual submissions.
    expected = {
        "ordinary": ("MATCHED_READBACK", 1, 1, 1), "retry": ("MATCHED_READBACK", 1, 2, 1),
        "exhausted": ("RETRY_LIMIT", 0, 2, 0), "missing": ("MISSING_EVIDENCE", 0, 0, 0),
        "revoked": ("NO_CONSENT", 0, 0, 0), "stale": ("STALE_EVIDENCE", 0, 0, 0),
        "interrupted": ("CHECK_PROVIDER", 0, 1, 0), "uncertain": ("CHECK_PROVIDER", 1, 1, 1),
        "revoked-after-effect": ("NO_CONSENT", 1, 1, 1),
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
                       ("simulate", {"case": "ordinary", "grant": True}),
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
            assert report["state"] == "invalid" and report["refused"] and report["facts"] == {}
            assert report["reason"] == ("UNKNOWN_TOOL" if params["name"] == "shell" else "INVALID_ARGUMENTS")
            code = 2
        else:
            answer = response["result"]
            report = answer["structuredContent"]
            assert json.loads(answer["content"][0]["text"]) == report
            case = params["arguments"]["case"]
            reason, effects, dispatches, attempts = expected[case]
            if params["name"] == "simulate":
                facts = report["facts"]
                assert (facts["effects"], facts["dispatches"], facts["attempts"]) == (effects, dispatches, attempts)
                if case in ("ordinary", "revoked"):
                    assert (facts["observed"], facts["proposed"]) == ("north", "west")
                    assert facts["revision"] == facts["required_revision"] == "map-7"
                if reason == "MATCHED_READBACK":
                    assert report["state"] == "verified" and facts["ledger"] == "confirmed"
            elif case not in ("stale", "missing", "revoked"):
                reason = "MATCH"
            held = reason not in ("MATCH", "MATCHED_READBACK")
            if held:
                assert report["state"] == "hold"
            assert answer["isError"] is report["refused"] is held and report["reason"] == reason
            owner = "integration-owner" if dispatches else "branch-controller"
            assert report["next_owner"] == (owner if held else None)
            assert report["facts"]["deal"] == "R-17" and report["facts"]["case"] == case
            code = 3 if held else 0
        assert report["fictional"] is True and report["authority"] == "none" and report["external_actions"] == 0
        other = json.loads(cli("call", params["name"], data=encode(params["arguments"]), code=code))
        assert other == report


def intervening_edit():
    # The provider records receipts, not live branches. Project each accepted
    # effect onto a test register so an accidental reapplication is observable.
    flow = portable.flow
    for case, reason in (("ordinary", "MATCHED_READBACK"), ("uncertain", "CHECK_PROVIDER")):
        with TemporaryDirectory() as temporary:
            folder = Path(temporary).resolve() / case
            prepared = flow.run(folder, start=case, pause_after="prepare")
            assert prepared["ledger"] == "prepared" and prepared["effects"] == 0
            with closing(sqlite3.connect(folder / flow.STORE, isolation_level=None)) as db:
                db.executescript("""
                    CREATE TABLE register(deal TEXT PRIMARY KEY, branch TEXT, revision TEXT);
                    INSERT INTO register VALUES('R-17', 'north', 'map-7');
                    CREATE TRIGGER apply_correction AFTER INSERT ON effect BEGIN
                        UPDATE register SET branch='west', revision='map-8' WHERE deal='R-17';
                    END;
                """)
                pending = flow.run(folder, pause_after="dispatch")
                assert pending["ledger"] == "attempted" and pending["effects"] == 1
                edit = db.execute("UPDATE register SET branch='east', revision='map-9' "
                                  "WHERE deal='R-17' AND branch='west' AND revision='map-8'")
                assert edit.rowcount == 1
                receipts = "SELECT unit, attempt, decision, receipt FROM effect"
                original = db.execute(receipts).fetchall()
                assert len(original) == 1 and original[0][0] == pending["operation_key"]
                for _ in range(2):
                    result = flow.run(folder)
                    assert result["reason"] == reason and result["operation_key"] == pending["operation_key"]
                    assert result["dispatches"] == result["attempts"] == result["effects"] == 1
                    assert db.execute("SELECT * FROM register").fetchall() == [("R-17", "east", "map-9")]
                    assert db.execute(receipts).fetchall() == original
                    visits = db.execute("SELECT operation FROM visit ORDER BY seq").fetchall()
                    assert visits == [("submit",), ("poll",)]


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
        intervening_edit()
        sources_and_experiment()
        read_only()
        assert not list(work.iterdir())
    print("Portable tools passed | 36 decisions, 11 refusals, newer edit preserved, framing, bounds, 27 experiment runs")
