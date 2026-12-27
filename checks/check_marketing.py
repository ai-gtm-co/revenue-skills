"""Exercise both standalone marketing skills and the review gate with fictional inputs."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-I", "-B", "-S"]
sys.path.insert(0, str(ROOT / "tools"))
from review_gate import ready

CLEAR = "gtm-creative-clearance"
CREDIT = "gtm-campaign-attribution"
CUT = "2026-11-30"
REVIEW = "2026-12-01"


def call(code, *argv, stdin=None):
    proc = subprocess.run([*PY, *argv], cwd=ROOT, input=stdin, capture_output=True, timeout=30)
    assert proc.returncode == code and not proc.stderr, (argv, proc.returncode, proc.stderr)
    return proc.stdout


def check(code, *argv):
    report = json.loads(call(code, *argv))
    result = report.get("result", report)
    assert result["state"] == {0: "REVIEW", 2: "INVALID", 3: "HOLD", 4: "UNVERIFIED"}[code]
    assert result["authority"] == "none" and result["external_actions"] == 0
    return result


def both(base, path):
    name = base.name
    agent, run = (base / "scripts" / f for f in ("agent.py", "run.py"))
    options = dict(skill=name, as_of=CUT, review_date=REVIEW, exit_code=0)
    demo = check(3, "gtm.py", "demo", name)
    assert demo["held"] == 1
    check(0, base / "scripts/compare.py", "--demo")
    assert json.loads(call(0, agent, "--describe"))["exits"]["UNVERIFIED"] == 4
    for script, flags in ((agent, ["--input"]), (run, [])):
        for example, code in (("repaired", 0), ("input", 3), ("hold", 4)):
            args = [script, *flags, base / f"examples/{example}.json", "--review-date", REVIEW]
            result = check(code, *args)
            raw = call(code, *args)
            assert ready(raw, **options) == (code == 0)
            if code == 4:
                assert not result.get("metrics") and "records" not in result
            if code:
                continue
            if script == run:
                assert ready(call(0, *args, "--aggregate"), **options)
                partial = json.loads(raw)
                partial["result"]["records"].pop()
                assert not ready(json.dumps(partial), **options)
                assert not ready(json.dumps(dict(json.loads(raw), state="REVIEW")), **options)
            assert not ready(raw, **dict(options, exit_code=3))
            assert not ready(raw, **dict(options, review_date=CUT))
            assert not ready(raw, **dict(options, skill=CLEAR if name == CREDIT else CREDIT))
            for change in ({"state": "UNKNOWN"}, {"state": None}, {"held": False}, {"held": 1},
                           {"population": "UNVERIFIED"}, {"reviewable": 0}, {"authority": "send"},
                           {"external_actions": False}, {"issues": {"BLOCK": 1}}, {"schema": "wrong"},
                           {"valid_through": CUT}, {"metrics": {}}, {"error": {}}, {"differences": {}}):
                modified = json.loads(raw)
                modified.get("result", modified).update(change)
                assert not ready(json.dumps(modified), **options), change
            assert not ready(raw.replace(b'"state":', b'"state":"HOLD","state":'), **options)
            assert not ready(raw.replace(b'"state":', b'"absent":'), **options)
            gate = ["tools/review_gate.py", "--skill", name, "--as-of", CUT, "--review-date", REVIEW, "--exit-code", "0"]
            assert json.loads(call(0, *gate, stdin=raw))["state"] == "REVIEW"
            assert json.loads(call(4, *gate, stdin=b"{}"))["state"] == "STOP"
        clean = [script, *flags, base / "examples/repaired.json"]
        check(2, *clean, "--review-date", "2026-11-29")
        check(2, *clean, "--review-date", "2026-11-31")
        check(2, script, *flags, path / "absent")
        stale = check(4, *clean, "--review-date", "2026-12-02")
        assert stale["issues"] == {"CONTROL_EXPIRED": 1} and not stale.get("metrics") and "records" not in stale


def clearance(base, path):
    sample = json.loads((base / "examples/input.json").read_bytes())
    grants = sample["tables"]["approvals"]
    grants[2]["withdrawn"] = True
    grants[3]["expires"] = "2026-12-04"  # Exactly the exclusive end
    grants[4].update(issued="2026-12-02", expires="2026-12-04")
    file = path / "packet.json"
    file.write_text(json.dumps(sample))
    agent = [base / "scripts/agent.py", "--input", file]
    first = check(3, *agent, "--records", "1")
    assert first["held"] == 3 and first["checked"] == 5 and first["page"]["held"] == 0
    assert first["page"]["has_more"] and not first["page"]["complete"]
    page = check(3, *agent, "--exceptions", "2")
    last = check(3, *agent, "--exceptions", "2", "--offset", str(page["next_offset"]))
    assert not last["page"]["has_more"] and not last["page"]["complete"] and last["next_offset"] is None
    assert [r["id"] for r in page["exceptions"] + last["exceptions"]] == ["B", "C", "E"]
    assert last["exceptions"][0]["values"]["uncovered"] == [
        {"first": "2026-12-01", "until": "2026-12-02"}, {"first": "2026-12-04", "until": "2026-12-06"}]
    assert check(3, *agent, "--exceptions", "10")["page"]["complete"]
    assert "records" not in check(3, base / "scripts/run.py", file, "--aggregate")
    raw = call(0, base / "scripts/agent.py", "--input", base / "examples/repaired.json", "--records", "1")
    assert not ready(raw, skill=CLEAR, exit_code=0, as_of=CUT, review_date=CUT)


def attribution(base, path):
    script = base / "scripts/attribution.py"
    repaired = base / "examples/repaired.json"
    sample = json.loads(repaired.read_bytes())
    touches = sample["tables"]["touches"]
    history = path / "history.csv"
    history.write_text("touch,recorded,opportunity\nT1,2026-11-04,O1\nT2,2026-11-08,\n"
                       "T3,2026-11-15,\nT4,2026-11-23,O2\n")
    args = [script, "--input", repaired, "--history", history, "--json"]
    assert check(3, *args)["unattributed_minor"] == 4000
    assert check(0, *args, "--restated")["unattributed_minor"] == 0
    history.write_text(history.read_text().replace("T4,", "T5,") + "T1,2026-11-04,O1\n")
    expected = dict(missing=["T4"], extra=["T5"], duplicate=["T1"])
    assert check(2, *args, "--private")["error"]["differences"]["ids"] == expected
    assert "ids" not in check(2, *args)["error"]["differences"]
    touches[-1]["id"] = "T5"
    touches.append(touches[0])
    file = path / "mismatch.json"
    file.write_text(json.dumps(sample))
    for argv in ([script, "--input", file, "--json"], [base / "scripts/agent.py", "--input", file],
                 [base / "scripts/run.py", file]):
        public = check(4, *argv)
        assert "ids" not in public["differences"]["touches"]
        private = check(4, *argv, "--private")
        assert private["differences"]["touches"]["ids"] == expected
        assert not private.get("metrics") and {"campaigns", "trace", "total_minor"}.isdisjoint(private)
    compare = [base / "scripts/compare.py", "--before", repaired, "--after", file]
    assert "ids" not in check(4, *compare, "--aggregate")["diagnostics"]["after"]["differences"]["touches"]
    result = check(4, *compare, "--private")
    assert "measures" not in result and result["diagnostics"]["after"]["differences"]["touches"]["ids"] == expected
    plan = json.loads(call(0, base / "scripts/agent.py", "--plan"))
    plan.update({k: sample[k] for k in ("scope", "as_of", "parameters", "currency")})
    for table, rows in sample["tables"].items():
        with (path / (table + ".csv")).open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            for row in rows:
                writer.writerow({k: str(v).lower() if type(v) is bool else v for k, v in row.items()})
    projection, register = path / "projection.json", path / "scope.json"
    projection.write_text(json.dumps(plan))
    register.write_text(json.dumps(sample["control"]))
    args = [script, "--csv", projection, "--register", register, "--json"]
    assert check(2, *args, "--private")["error"]["differences"]["touches"]["ids"] == expected
    assert "ids" not in check(2, *args)["error"]["differences"]["touches"]


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions.")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        for name, cases in ((CLEAR, clearance), (CREDIT, attribution)):
            base = path / name
            call(0, "gtm.py", "copy", name, "--to", base)
            both(base, path)
            cases(base, path)
    print("Standalone marketing reviews, roster diagnostics, timing, pagination and gate passed.")
