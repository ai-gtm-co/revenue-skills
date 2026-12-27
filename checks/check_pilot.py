"""Run the offline review, withdrawal and blinded comparison with fictional data."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pilot import INVENTORY, SOURCES, assess, checkout


def run(*args, reject=False):
    result = subprocess.run([sys.executable, "-I", "-B", "-S", ROOT / "pilot.py", "--tools-dir", base, *args],
                            capture_output=True, timeout=30)
    if reject:
        assert result.returncode == 2 and not result.stdout, result.stdout
        return
    assert result.returncode == 0 and not result.stderr, result.stderr
    return json.loads(result.stdout)


def check_gates(tmp, report):
    assert report["reviewer_results"] is None and report["external_actions"] == 0
    memos = report["memos"]
    assert memos["dispatch"]["state"] == "SHADOW_REVIEW"
    assert "ownership" in memos["close"]["blockers"] and "access" in memos["lookup"]["blockers"]
    for key, ids in (("dispatch", ["L4"]), ("lookup", ["Q5", "Q6", "Q8"]), ("close", ["W04", "W05", "W06", "W07"])):
        memo = memos[key]
        assert memo["deployment"] == "BLOCKED"
        assert memo["claims"]["observation"]["value"]["exceptions"] == ids
        assert len(memo["readiness"]) == 8
        for name, gate in memo["readiness"].items():
            if gate["score"] == 0:
                assert gate["remediation"] and gate["retest"] and name in memo["blockers"]

    path = tmp / "inventory.json"
    for field, blocker in (("owner", "ownership"), ("data_rights", "access"), ("objective", "objective")):
        rows = json.loads(INVENTORY.read_bytes())
        del rows["dispatch"][field]
        path.write_text(json.dumps(rows), encoding="utf8")
        current = run("--inventory", path)["memos"]["dispatch"]
        assert current["state"] == "HOLD" and blocker in current["blockers"]
        assert current["readiness"][blocker]["retest"] and current["readiness"][blocker]["remediation"]
    row = dict(report["discovery_inputs"]["dispatch"], change_hours=8, review_budget_minutes=720)
    observed = dict(total=5, complete=5, exceptions=["L4"])
    models = memos["dispatch"]["claims"]["economics"]["value"]
    assert all(g["score"] for g in assess(row, observed, models).values())
    row.update(change_hours=9, review_budget_minutes=719)
    observed["exceptions"].append("L2")
    failed = assess(row, observed, models)
    assert {k for k, g in failed.items() if not g["score"]} == {"owner_capacity", "exception_rate", "change_burden"}
    rows["dispatch"]["data_rights"] = 1
    path.write_text(json.dumps(rows), encoding="utf8")
    run("--inventory", path, reject=True)
    path.write_bytes(b'{"owner":null,"owner":"lead"}')
    run("--inventory", path, reject=True)


def withdrawal(tmp, report):
    for label, _ in SOURCES.values():
        path = tmp / label
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((ROOT / label).read_bytes())
    assert run("--evidence-dir", tmp) == report
    for key, (label, _) in SOURCES.items():
        path = tmp / label
        raw = path.read_bytes()
        path.unlink()
        for status in ("MISSING", "CHANGED"):
            memos = run("--evidence-dir", tmp)["memos"]
            assert memos[key]["state"] == "HOLD"
            for name in ("observation", "disposition"):
                claim = memos[key]["claims"][name]
                assert claim["flags"] == {key: status} and claim["value"] is None
            assert memos[key]["claims"]["economics"] == report["memos"][key]["claims"]["economics"]
            assert all(memos[k] == report["memos"][k] for k in SOURCES if k != key)
            path.write_bytes(raw + b" ")
        path.write_bytes(raw)
    book = tmp / "cost.json"
    for status in ("MISSING", "CHANGED"):
        for key, memo in run("--assumptions", book)["memos"].items():
            assert memo["state"] == "HOLD" and memo["claims"]["economics"]["flags"] == {"assumptions": status}
            assert memo["claims"]["observation"] == report["memos"][key]["claims"]["observation"]
        book.write_bytes((checkout(base, "forecast-backtest") / "forecast/examples/pilot.json").read_bytes() + b" ")


def blind(tmp, report):
    sheet = run("--blind")
    form = sheet["ballot"]
    assert form["packet_sha256"] == report["packet_sha256"] and form["reviewer"] is None
    assert all(v == dict(choice=None, reason=None) for v in form["decisions"].values())
    options = {"eliminate", "simplify", "standardize", "assist", "automate", "defer"}
    for case in sheet["packet"]["cases"].values():
        assert case.keys() == {"discovery", "observation", "simulations", "readiness"}
        assert case["simulations"].keys() == case["readiness"].keys() == options
    for choice in sorted(options):
        memo = run("--choose", "dispatch=" + choice)["memos"]["dispatch"]
        assert memo["choice"] == choice
        assert memo["claims"]["economics"]["value"] == sheet["packet"]["cases"]["dispatch"]["simulations"][choice]
        if choice in ("automate", "defer"):
            assert memo["state"] == "HOLD"
    run("--choose", "unknown=assist", reject=True)
    run("--choose", "dispatch=send", reject=True)
    run("--choose", "dispatch=assist", "--choose", "dispatch=defer", reject=True)
    run("--blind", "--choose", "dispatch=assist", reject=True)

    left, right = tmp / "left.json", tmp / "right.json"
    form["reviewer"] = "A"
    for item in form["decisions"].values():
        item.update(choice="defer", reason="Insufficient sample")
    left.write_text(json.dumps(form), encoding="utf8")
    run("--compare", left, left, reject=True)
    form["reviewer"] = "B"
    form["decisions"]["dispatch"] = dict(choice="assist", reason="Paired verification")
    right.write_text(json.dumps(form), encoding="utf8")
    tally = run("--compare", left, right)
    edition = sheet["packet"]["edition"]
    assert edition == report["edition"] == tally["edition"]
    assert edition["inventory_sha256"] == sha256(INVENTORY.read_bytes()).hexdigest()
    for project, script in (("revenue-skills", "pilot.py"), ("forecast-backtest", "pilot_cost.py"),
                            ("sales-claim-checker", "pilot_memo.py")):
        expected = sha256((checkout(base, project) / script).read_bytes()).hexdigest()
        assert edition["implementation_sha256"][project + "/" + script] == expected
    revised = tmp / "reformatted.json"
    revised.write_bytes(INVENTORY.read_bytes() + b"\n")
    assert run("--inventory", revised)["memos"] == report["memos"]
    run("--compare", left, right, "--inventory", revised, reject=True)
    assert (tally["matches"], tally["total"], tally["independence"]) == (2, 3, "unverified")
    assert [v["reason"] for v in tally["disagreements"]["dispatch"]] == ["Insufficient sample", "Paired verification"]
    run("--compare", left, right, "--evidence-dir", tmp / "absent", reject=True)
    form["decisions"]["lookup"]["reason"] = " "
    right.write_text(json.dumps(form), encoding="utf8")
    run("--compare", left, right, reject=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--tools-dir", type=Path, default=ROOT.parents[1])
    base = parser.parse_args().tools_dir.resolve()
    baseline = run()
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        check_gates(tmp, baseline)
        withdrawal(tmp, baseline)
        blind(tmp, baseline)
    print("Passed readiness, options, evidence withdrawal, scoped flags and fictional ballot checks.")
