"""Reconcile fictional movement, including missing records and reporting definitions."""
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples/week"
PY = [sys.executable, "-I", "-B", "-S", ROOT / "ops.py"]


def compare(path, *opts, code=4):
    p = subprocess.run([*PY, "week", EX/"before.csv", path, "--from-date", "2027-01-12",
                        "--as-of", "2027-01-19", *opts], capture_output=True, timeout=20)
    assert p.returncode == code and not p.stderr, (p.stdout, p.stderr)
    assert b'"R1"' not in p.stdout and b"North" not in p.stdout
    return json.loads(p.stdout)


with TemporaryDirectory() as tmp:
    path = Path(tmp)/"now.csv"
    output = Path(tmp)/"review.json"
    data = (EX/"after.csv").read_bytes()
    path.write_bytes(data)
    report = compare(path, "--out", output, "--rules", EX/"stages.json")
    assert report["authority"] == "none" and report["population"] == "UNVERIFIED"
    assert report["counts"] == dict(transfer=1, stage_change=1, amount_change=1, slipped=1,
                                    won=1, reopened=1, absent=1, entered=1)
    assert report["bridge_minor"]["USD"] == dict(opening=460000, ending=434500, change=-30000,
                                                 absent=-140000, entered=90000, reopened=54500)
    assert report["stage_effect_minor"]["EUR"] == dict(headline=-44920, same_rule_change=-71000, rule_effect=26080)
    assert json.loads(output.read_bytes())["changes"][0]["before"]["row"] == 2
    compare(path, "--out", output, code=2)
    compare(path, "--as-of", "2027-01-01", code=2)
    path.write_bytes(data.replace(b"R6,", b"R1,"))
    compare(path, code=2)
    path.write_bytes(data.replace(b"2900.00", b""))
    result = compare(path)
    assert "bridge_minor" not in result and result["counts"]["slipped"] == 1
    path.write_bytes(data.replace(b"2900.00,USD", b"2900.00,EUR"))
    result = compare(path)
    assert result["bridge_minor"]["EUR"]["reclassified_in"] == 290000
    assert result["bridge_minor"]["USD"]["reclassified_out"] == -320000
    path.write_bytes(data.replace(b"Proposal", b"Custom"))
    compare(path, code=2)
print("Weekly movement, stage effects, missing evidence and privacy passed.")
