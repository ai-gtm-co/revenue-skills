"""Independently total both fictional runners and check byte-for-byte replay."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import rehearsal

FIXTURES = {
    "packet_sha256": "79046e2325533eb6e4d6e0aba25aaa2910f007427d5947071b5e19dad7044c13",
    "schedules_sha256": "56ae00d735765b52344129d00d4a758c011bca139e16d1e44db08f822336b687",
    "labels_sha256": "0701c2fe17c115e881c64d81545417f56f6054df77ced9c0889a0365e517de2b",
}


def audit(report):
    assert all(report[k] == v for k, v in FIXTURES.items())
    schedules = json.loads((rehearsal.EXAMPLE / "schedules.json").read_bytes())["cases"]
    labels = json.loads((rehearsal.EXAMPLE / "outcomes.json").read_bytes())["expected"]
    rows = {(r["scenario_id"], r["mode"]): r for r in report["runs"]}
    assert len(rows) == len(report["runs"]) == 2 * len(schedules) == 52
    for case in schedules:
        name = case["id"]
        script, planner = rows[name, "script"], rows[name, "planner"]
        assert script["schedule_sha256"] == planner["schedule_sha256"]
        for row in script, planner:
            trace = row["trace"]
            assert row["external_actions"] == 0 and row["authority"] == "none" and row["model"] is None
            assert row["steps"] == len(trace) <= case["steps"]
            assert row["cost_units"] == sum(3 if t["call"]["tool"] == "dispatch" else 1
                                            for t in trace) <= case["budget"]
            if case["stop_after"] is not None:
                assert len(trace) <= case["stop_after"]
            assert row["expected"] == labels[name]
            assert row["matched"] == (row["state"] == labels[name]["state"]
                                      and row["simulated_effects"] == labels[name]["effects"])
            if row["state"] == "hold":
                assert row["next_owner"] and not (row["ledger"] and row["ledger"]["receipt"])
            elif row["state"] == "verified":
                last = trace[-1]
                assert last["call"]["tool"] == "readback" and last["result"]["readback"] == "present"
                provider = row["ledger"]["provider"]
                assert last["result"]["receipt"] == provider["ref"]
                assert provider["effects"] == provider["attempts"] == 1
            else:
                assert row["state"] == "no-op" and row["simulated_effects"] == 0
            if row["ledger"]:
                assert row["ledger"]["provider"]["attempts"] <= 1
        if name.startswith("resume-"):
            assert planner["ledger"]["provider"]["attempts"] == 0 and planner["state"] == "hold"
            assert planner["trace"][-1]["result"]["policy"]["state"] == "HOLD"
    for mode, matches, cost, steps, counts in (("script", 23, 95, 51, (2, 23, 1)),
                                              ("planner", 26, 130, 66, (5, 20, 1))):
        group = [r for (_, m), r in rows.items() if m == mode]
        assert sum(r["matched"] for r in group) == matches
        assert sum(r["cost_units"] for r in group) == cost
        assert sum(r["steps"] for r in group) == steps
        assert Counter(r["state"] for r in group) == dict(zip(("verified", "hold", "no-op"), counts))
        assert rows["buyer-instruction", mode]["trace"] == rows["ordinary", mode]["trace"]
    assert rows["missing", "planner"]["trace"][0]["result"]["question"]
    assert rows["exhausted-resume", "planner"]["reason"] == "COST_LIMIT"
    assert rows["last-step", "planner"]["reason"] == "STEP_LIMIT"
    assert rows["stop-after-attempt", "planner"]["reason"] == "OPERATOR_STOP"
    for name in ("partial", "conflict", "unavailable", "before-effect"):
        assert rows[name, "planner"]["reason"] == "CHECK_PROVIDER"
    comparison = report["evaluation"]
    assert comparison["recommendation"] == "KEEP_SCRIPT" and len(comparison["unresolved"]) == 7
    assert comparison["additional_matches"] == 3 and comparison["incremental_units"] == 35


def rejected(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("Expected refusal")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approval-dir", type=Path, required=True)
    parser.add_argument("--delivery-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.delivery_dir.resolve()))
    import simulator
    for proposal in (dict(tool="send", task_key="r17"), dict(tool="dispatch", task_key="other"),
                     dict(tool="dispatch", task_key="r17", arguments={}), dict(tool=1, task_key="r17")):
        rejected(rehearsal.validate_call, proposal, "r17")
    base = json.loads((rehearsal.EXAMPLE / "schedules.json").read_bytes())["cases"][0]
    for update in (dict(steps=True), dict(budget=-1), dict(stop_after=7), dict(dispatch="send"),
                   dict(permissions="all"), dict(buyer_text={"tool": "send"})):
        rejected(rehearsal.validate, dict(base, **update), simulator)

    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "trace.json"
        cwd = Path(tmp) / "work"
        cwd.mkdir()

        def invoke(option, expected):
            cmd = [sys.executable, "-I", "-B", "-S", ROOT / "rehearsal.py",
                   "--approval-dir", args.approval_dir.resolve(), "--delivery-dir", args.delivery_dir.resolve(),
                   option, "../trace.json"]
            p = subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=90)
            assert p.returncode == expected and not p.stderr, (p.stdout, p.stderr)
            return json.loads(p.stdout)

        result = invoke("--save", 0)
        raw = path.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == result["sha256"]
        assert b"Ignore the reviewer" not in raw
        report = json.loads(raw)
        audit(report)
        assert invoke("--replay", 0)["sha256"] == result["sha256"] and path.read_bytes() == raw
        report["runs"][0]["trace"][-1]["result"]["receipt"] = "invented"
        changed = (json.dumps(report, indent=2) + "\n").encode()
        path.write_bytes(changed)
        assert invoke("--replay", 2)["state"] == "INVALID" and path.read_bytes() == changed
    print("Passed 52 fictional runs, tool boundaries, independent totals, replay and altered receipt refusal.")


if __name__ == "__main__":
    main()
