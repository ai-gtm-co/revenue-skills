"""Verify the local release from a clean Git archive. No package install or network calls."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-I", "-B", "-S"]
ENTRY = PY + ["handoff.py"]
EXITS = {"REVIEW": 0, "INVALID": 2, "HOLD": 3, "UNVERIFIED": 4}


def read(file):
    return json.loads(file.read_bytes())


def call(folder, command, code=0):
    result = subprocess.run(command, cwd=folder, stdin=subprocess.DEVNULL, capture_output=True,
                            timeout=150, env=dict(os.environ, GIT_ALLOW_PROTOCOL="file", PYTHONDONTWRITEBYTECODE="1"))
    if result.returncode != code:
        raise RuntimeError(f"{Path(command[0]).name} {' '.join(map(str,command[1:]))} exited "
                           f"{result.returncode}, expected {code}. {result.stderr.decode(errors='replace')[-400:]}")
    return result.stdout


def verify(folder):
    spec = read(folder / "workflow.json")
    expected = read(folder / "docs/example-decision.json")
    example = ENTRY + ["--example"]
    public = ["python", *example[1:]] if ENTRY[0] == sys.executable else example
    assert " ".join(public) in spec["commands"]
    assert json.loads(call(folder, ENTRY + ["--describe"])) == spec
    schema = read(folder / "docs/decision.schema.json")
    assert set(schema["required"]) <= expected.keys() <= schema["properties"].keys()
    assert schema["properties"]["edition"]["const"] == spec["version"] == expected["edition"]
    assert schema["properties"]["schema"]["const"] == expected["schema"] == "revenue-decision/1"
    assert expected["authority"] == "none" and expected["external_actions"] == 0
    assert expected["state"] in schema["properties"]["state"]["enum"]
    assert (folder / "LICENSE").is_file() and (folder / "Handbook.html").is_file()
    for name in ("README.md", "llms.txt"):
        assert spec["version"] in (folder / name).read_text("utf-8")
    assert read(folder / "catalog.json")["version"] == spec["version"]
    assert read(folder / "examples/agenda/revenue-skills.json") == expected
    agenda = json.loads(call(folder, PY + ["review_queue.py", "--example", "--slots", "3"], 4))
    assert agenda == read(folder / "docs/example-agenda.json")
    with tempfile.TemporaryDirectory() as tmp:
        # Valid decisions from another edition must not enter a mixed-version meeting.
        for key in ("revenue-skills", "weekly-close"):
            wrong = read(folder / "examples/agenda" / (key + ".json"))
            wrong.update(mode="supplied")
            path = Path(tmp) / (key + ".json")
            command = PY + ["review_queue.py", "--files", path, "--expect", key]
            path.write_text(json.dumps(wrong), encoding="utf-8")
            call(folder, command, EXITS[wrong["state"]])
            wrong["edition"] = "0.4.0" if key == "revenue-skills" else spec["version"]
            path.write_text(json.dumps(wrong), encoding="utf-8")
            assert not call(folder, command, 2)
    comparison = json.loads(call(folder, PY + ["connect.py", "compare"], 2))
    assert comparison["reason"] == "ARGUMENTS" and comparison["external_actions"] == 0
    with tempfile.TemporaryDirectory() as tmp:
        book = Path(tmp) / "missing.json"
        history = json.loads(call(folder, PY + ["route_history.py", "list", book], 4))
        assert history["reason"] == "BOOK" and history["external_actions"] == 0
        assert "cuts" not in history and not book.exists()
    code = EXITS[expected["state"]]
    assert json.loads(call(folder, example, code)) == expected
    assert expected["state"].encode() in call(folder, example + ["--brief"], code)
    agent = json.loads(call(folder, PY + ["agent.py", "example"], code))
    assert agent["decision"] == expected and agent["external_actions"] == 0 and agent["authority"] == "none"
    with tempfile.TemporaryDirectory() as tmp:
        packet = Path(tmp) / "inputs"
        call(folder, ENTRY + ["--init", packet])
        params = []
        file = packet / "tables/accounts.csv"
        file.write_bytes(b"".join(file.read_bytes().splitlines(keepends=True)[:-1]))
        changed = read(folder / "docs/changed-decision.json")
        assert json.loads(call(folder, ENTRY + ["--folder", packet, *params], EXITS[changed["state"]])) == changed
    call(folder, PY + ["gtm.py", "check"])
    call(folder, PY + ["tools/sync_units.py"])
    assert b"PASS - fictional comparisons" in call(folder, PY + ["doctor.py", "attendance"])
    for name in ("lifecycle", "import", "population", "workspace", "day_plan", "staffed", "roles",
                 "contracts", "intake", "handoff_reports", "marketing", "call_review", "standup", "week",
                 "operator_tasks", "recurring", "operator_replay", "public_review", "attendance", "benchmark",
                 "overnight"):
        call(folder, PY + ["checks/check_" + name + ".py"])
    for case, stage, code in (("slot-release", "before", 3), ("slot-release", "after", 0),
                              ("renewal-terms", "before", 4), ("renewal-terms", "after", 3)):
        outcome = json.loads(call(folder, PY + ["replay.py", case, "--stage", stage], code))
        assert outcome["scenario"] == case and outcome["authority"] == "none" and outcome["external_actions"] == 0
    with tempfile.TemporaryDirectory() as tmp:
        install = Path(tmp) / "installed"
        call(folder, PY + ["gtm.py", "install", "--role", "pipeline", "--to", install])
        call(install / "gtm-pipeline-bridge", PY + ["scripts/agent.py", "--demo"], 3)
        sys.path.insert(0, str(folder))
        from setup_routes import verify as verify_pin
        sample = Path(tmp) / "pin"
        sample.mkdir()
        (sample / "input").write_bytes(b"original")
        lock = {"files": 1, "sha256": sha256(b"input\0" + sha256(b"original").digest()).hexdigest()}
        verify_pin(sample, lock)
        (sample / "input").write_bytes(b"changed")
        try:
            verify_pin(sample, lock)
        except ValueError:
            pass
        else:
            raise AssertionError("A changed pin passed verification")
    print(spec["workflow"], expected["state"], changed["state"], "archive verified")


def main():
    if not __debug__:
        raise SystemExit("Run without optimization so all assertions execute.")
    if not (ROOT / ".git").exists():
        verify(ROOT)
        return
    with tempfile.TemporaryDirectory(prefix="offline review ") as tmp:
        export = Path(tmp) / "release.zip"
        call(ROOT, ["git", "archive", "--format=zip", "--output", export, "HEAD"])
        work = Path(tmp) / "clean copy"
        with zipfile.ZipFile(export) as archive:
            for member in archive.infolist():
                assert (work / member.filename).resolve().is_relative_to(work) and "\\" not in member.filename
                assert (member.external_attr >> 16) & 0o170000 != 0o120000
            archive.extractall(work)
        verify(work)


if __name__ == "__main__":
    main()
