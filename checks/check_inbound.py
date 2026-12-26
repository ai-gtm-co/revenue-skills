"""Run the three fictional process CLIs end to end in a fresh local folder."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from connect import checkout
from workflows.ops_io import decode, read, write


def call(script, output, code=0, **options):
    args = [sys.executable, "-I", "-B", "-S", script, "--save", output]
    for k, v in options.items():
        args.extend(["--" + k.replace("_", "-"), v])
    proc = subprocess.run(args, capture_output=True, stdin=subprocess.DEVNULL, timeout=90)
    assert proc.returncode == code and not proc.stderr, (script.name, proc.stdout, proc.stderr)
    data = decode(proc.stdout)
    assert data["authority"] == "none" and data["external_actions"] == 0
    if code == 2:
        assert data["state"] == "INVALID" and not output.exists()
        return
    packet = decode(read(output))
    assert packet["authority"] == "none" and packet["external_actions"] == 0
    if script.name == "diagnose.py":
        assert packet["state"] == data["state"] == ("WITHHOLD" if code else "RECOMMEND_REVIEW")
        assert bool(packet["recommendation"]) == (code == 0)
    return packet


def audit(run, staffing):
    workers = {worker["id"]: worker for worker in staffing["workers"]}
    for scenario in run["scenarios"].values():
        windows = scenario["windows"]
        for policy in ("edf", "matching"):
            plan = scenario[policy]
            occupied = set()
            assert plan["available_minutes"] == sum(b-a for spans in windows.values() for a, b in spans)
            for row in plan["outcomes"]:
                if row["unfinished"] or row["breached"]:
                    assert row["reasons"] and (row["evidence"] or "missing_observation" in row["reasons"])
                if row["unfinished"]:
                    assert row["worker"] is row["start"] is row["end"] is None
                    continue
                key = row["worker"]
                a, b = row["start"], row["end"]
                assert row["territory"] in workers[key]["territories"]
                assert row["served_queue"] in workers[key]["queues"]
                if row["served_queue"] != row["queue"]:
                    assert row["wait"] >= staffing["escalate_after"]
                    assert staffing["spillover"][row["queue"]] == row["served_queue"]
                assert any(x <= a < b <= y for x, y in windows[key])
                assert row["arrival"] <= row["ready"] <= a and b - a == row["minutes"]
                assert row["wait"] == a - row["arrival"] and row["breached"] == (b > row["due"])
                for minute in range(a, b):
                    assert (key, minute) not in occupied
                    occupied.add((key, minute))
            assert plan["used_minutes"] == len(occupied) <= plan["available_minutes"]
        for a, b in zip(scenario["edf"]["outcomes"], scenario["matching"]["outcomes"], strict=True):
            assert all(a[k] == b[k] for k in ("lead", "queue", "territory", "arrival", "ready",
                                               "minutes", "due", "evidence"))


def suite(base, temp):
    weekly, router = (checkout(base, repo) for repo in ("weekly-close", "lead-routing"))
    exporter, simulate, diagnose = weekly / "process_events.py", router / "simulate.py", ROOT / "diagnose.py"
    source = weekly / "cases/inbound.json"
    events = temp / "events.json"
    packet = call(exporter, events, source=source)
    assert packet["meetings"] == 1 and len(packet["cases"]) == 6
    for name, code in (("stable", 0), ("unstable", 3)):
        staffing = router / f"examples/{name}.json"
        run = temp / f"{name}.json"
        data = call(simulate, run, events=events, staffing=staffing)
        audit(data, decode(read(staffing)))
        out = temp / f"{name}-report.json"
        report = call(diagnose, out, code, events=events, staffing=staffing, run=run, tools_dir=base)
        observed = report["observed"]
        assert observed["late_by_queue"] == {"Q1": 2, "Q3": 1}
        assert observed["repeated_steps"][0]["repeats"] == {"transfer": 1}
        assert sorted(v["count"] for v in observed["variants"]) == [1, 5]
        pair = report["comparisons"]["base"]
        for policy, expected in (("edf", (0, 35, 35, 1, 65)), ("matching", (0, 30, 30, 0, 56))):
            assert tuple(pair[policy][k] for k in ("p50", "p95", "max_wait", "breaches", "total_wait")) == expected
        assert any(c["lead"] == "L3" and c["wait_delta"] == 16 for c in pair["displaced_work"])
        if code:
            assert set(report["blockers"]) == {"minute_longer", "burst"}
        else:
            assert not report["blockers"] and pair["edf"]["available_minutes"] == 495
            assert report["comparisons"]["burst"]["edf"]["breaches"] == 4
            assert report["comparisons"]["specialist_out"]["edf"]["available_minutes"] == 345
            repeat = temp / "repeat.json"
            call(diagnose, repeat, events=events, staffing=staffing, run=run, tools_dir=base)
            assert read(repeat) == read(out)

    invalid = temp / "invalid.json"
    tampered = temp / "tampered.json"
    data["scenarios"]["base"]["edf"]["outcomes"][0]["wait"] = False
    write(tampered, data)
    call(diagnose, invalid, 2, events=events, staffing=staffing, run=tampered, tools_dir=base)
    call(diagnose, invalid, 2, events=events, staffing=router / "examples/stable.json", run=run, tools_dir=base)
    forged = temp / "forged.json"
    packet["cases"][0]["queue"] = "Q9"
    write(forged, packet)
    call(simulate, invalid, 2, events=forged, staffing=staffing)
    call(diagnose, invalid, 2, events=forged, staffing=staffing, run=run, tools_dir=base)
    duplicate = temp / "duplicate.json"
    write(duplicate, b'{"scope":"S1","scope":"S2"}')
    call(exporter, invalid, 2, source=duplicate)
    call(simulate, invalid, 2, events=events, staffing=duplicate)

    partial = decode(read(source))
    partial["events"] = [e for e in partial["events"] if e["event_id"] != "E9"]
    raw, missing, replay = (temp / f"{n}.json" for n in ("partial", "missing", "replay"))
    write(raw, partial)
    call(exporter, missing, source=raw)
    stable = router / "examples/stable.json"
    audit(call(simulate, replay, events=missing, staffing=stable), decode(read(stable)))
    hold = call(diagnose, temp / "hold.json", 3, events=missing, staffing=stable, run=replay, tools_dir=base)
    assert "missing_observation" in hold["blockers"]
    assert "start" in hold["observed"]["missing"][0]["missing"]
    assert hold["comparisons"]["base"]["matching"]["unfinished"] == 1


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--tools-dir", type=Path, required=True)
    with TemporaryDirectory() as folder:
        suite(p.parse_args().tools_dir.resolve(), Path(folder).resolve())
    print("PASS CLI replay, recommendation, perturbation hold, missing evidence, access and drift")
