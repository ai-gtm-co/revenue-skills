"""Reproduce the fictional four-cut review and refuse mismatched evidence."""
from argparse import ArgumentParser
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import four_fridays as audit
from workflows.friday_fixture import DATES, PLAN, SCENARIOS
from workflows.ops_io import Stop, decode, read, write


def run(base, mode, root, code=0, *extra):
    result = subprocess.run([sys.executable, "-I", "-B", "-S", ROOT / "four_fridays.py", mode, root,
                             "--tools-dir", base, *extra], capture_output=True, timeout=360)
    assert result.returncode == code, (result.stdout, result.stderr)
    assert not any(s in result.stdout for s in (b"FX900", b"operator-a", b"reviewer-c", b"repair-c-"))
    answer = decode(result.stdout)
    assert answer["authority"] == "none" and answer["external_actions"] == 0
    if code:
        assert answer["state"] == "INVALID" and not {"totals", "cuts", "diagnosis"} & answer.keys()
    return answer


@contextmanager
def changed(path, value):
    original = read(path)
    path.write_bytes(value if isinstance(value, bytes) else json.dumps(value).encode())
    try:
        yield
    finally:
        path.write_bytes(original)


def refuses(fn, *args):
    try:
        fn(*args)
    except Stop:
        return
    raise AssertionError("Accepted mismatched evidence")


def completed_checks(base, root, temp):
    # Exercise the reference format with fictional bytes only. No field scores.
    reference = temp / "completed.json"
    approval = temp / "approval.json"
    expected = {day: {name: sha256(read(root / day / name)).hexdigest()
                      for name in ("verdicts.csv", "evidence.json")} for day in DATES}
    write(reference, expected)
    original = audit.freeze(root, "score")
    audit.check_reference(root, approval, reference, original)
    assert original[reference] == sha256(read(reference)).hexdigest()
    for invalid in (None, approval, root / "completed.json", temp / "absent.json"):
        refuses(audit.check_reference, root, approval, invalid, original)
    for invalid in (dict(list(expected.items())[:-1]), dict(expected, extra={}),
                    {**expected, DATES[1]: expected[DATES[0]]},
                    {**expected, DATES[0]: {"verdicts.csv": expected[DATES[0]]["verdicts.csv"]}}):
        with changed(reference, invalid):
            refuses(audit.check_reference, root, approval, reference, original)
    run(base, "score", root, 2, "--reference", reference)
    first = root / DATES[0]
    verdicts, evidence = first / "verdicts.csv", first / "evidence.json"
    edited = decode(read(evidence))
    for timing in edited["timing"].values():
        timing["minutes"] += 1
    for path, replacement in ((verdicts, read(verdicts).replace(b",unsure,", b",clear,")), (evidence, edited)):
        with changed(path, replacement):
            assert "fictional verdicts" in run(base, "score", root, 2)["next"]
            refuses(audit.check_reference, root, approval, reference, audit.freeze(root, "score"))
    with changed(evidence, read(evidence) + b" "):
        refuses(audit.check_reference, root, approval, reference, audit.freeze(root, "score"))
    print("Refused same-cut verdict and time edits, missing, incomplete and substituted references.", flush=True)


def check(base, temp):
    root = temp / "private"
    report = run(base, "demo", root)
    assert report == decode(read(root / "results.json"))
    assert report["revision"] == "46e29aac38ef2bedfa2db571bf15c9478e1be50c"
    assert report["fictional"] is True and report["adoption"] == "untested"
    assert report["state"] == "SCORED" and len(report["cuts"]) == 4
    totals = report["totals"]
    assert (totals["population"], totals["selected"], totals["disagreements"], totals["material"]) == (36, 21, 8, 5)
    assert totals["unknown_deal_cuts"] == 1 and totals["unresolved"] == 4
    assert totals["corrections"] + totals["uncorrected_issues"] == 11
    assert totals["minutes"] == {"baseline": 98, "proposed": 90}
    assert report["diagnosis"]["top"]["fridays"] == 4 and not report["diagnosis"]["changes_applied"]
    assert (dict(method="proposed", error="sampled_miss", reason="stage", fridays=4, cases=4)
            in report["diagnosis"]["recurring"])
    assert all(r["reason"] != "amount" for r in report["diagnosis"]["recurring"])
    print("Four frozen population reviews scored.", flush=True)
    for i, cut in enumerate(report["cuts"]):
        assert cut["date"] == DATES[i] and cut["scenario_id"] == SCENARIOS[i]
        assert cut["operator_number"] == 1 + i // 2 and cut["handoff"]["assistance"] == (i == 2)
        assert cut["unknown_exposure"] == dict(unbounded=False, deals=int(i == 1))
        assert cut["exclusions_minor"]["USD"]["closed"] == 22400
        assert cut["exclusions_minor"]["EUR"]["outside_rule_or_window"] == 82000
        assert cut["population_state"] == cut["route_state"] == "HOLD"
        folder = root / cut["date"]
        blind = audit.rows(read(folder / "blind.csv"), audit.BLIND)
        population = audit.rows(read(folder / "candidates.csv"), ["case_id", "baseline", "proposed", "material"])
        assert all(k.startswith("c-") and v == ["", cut["cut_sha256"]] for k, v in blind.items())
        required = {k for k, (a, b, m) in population.items() if a != b or m == "1"}
        assert required <= blind.keys() < population.keys()
        assert {population[k][0] for k in set(blind) - required} == {"0", "1"}
        verdicts = audit.rows(read(folder / "verdicts.csv"), audit.BLIND)
        for col, method in enumerate(audit.METHODS):
            tally = cut["reviewed_counts"][method]
            assert sum(tally.values()) == len(blind)
            for label, decision, flag in (("false_alarm", "clear", "1"), ("sampled_miss", "issue", "0"),
                                          ("confirmed", "issue", "1"), ("cleared", "clear", "0")):
                assert tally[label] == sum(verdicts[k][0] == decision and population[k][col] == flag for k in blind)

    before = {p: read(p) for p in root.rglob("*") if p.is_file()}
    assert run(base, "score", root) == report
    run(base, "demo", root, 2)
    assert before == {p: read(p) for p in root.rglob("*") if p.is_file()}
    print("Read-only replay and independent sample tallies match.", flush=True)
    completed_checks(base, root, temp)
    folder = root / DATES[0]
    verdicts = folder / "verdicts.csv"
    original = read(verdicts)
    binding = report["cuts"][0]["cut_sha256"]
    selected = audit.rows(read(folder / "blind.csv"), audit.BLIND)
    args = (folder, PLAN, 0, selected, binding)
    for invalid in (original.replace(b",issue,", b",yes,"), original + original.splitlines(True)[1],
                    original.replace(binding.encode(), b"0" * 64), read(root / DATES[1] / "verdicts.csv"),
                    b"".join(original.splitlines(True)[:-1])):
        with changed(verdicts, invalid):
            refuses(audit.evidence_for, *args)
    evidence = folder / "evidence.json"
    for path, value in [(("reviewer",), PLAN["selector"]), (("timing", "baseline", "task"), "other"),
                        (("timing", "proposed", "minutes"), True), (("timing", "baseline", "cut_sha256"), "old"),
                        (("handoff", "operator"), PLAN["operators"][1]), (("handoff", "edited_input"), True)]:
        data = decode(read(evidence))
        obj = data
        for k in path[:-1]:
            obj = obj[k]
        obj[path[-1]] = value
        with changed(evidence, data):
            refuses(audit.evidence_for, *args)
    data = decode(read(evidence))
    unsure = next(k for k, (v, _) in audit.rows(original, audit.BLIND).items() if v == "unsure")
    data["findings"][unsure]["correction"] = "imaginary"
    with changed(evidence, data):
        refuses(audit.evidence_for, *args)
    receipt = decode(read(folder / "receipt.json"))
    plan, seal, grant = audit.protocol(root, None)
    sheet = folder / "spreadsheet.csv"
    for a, b in ((b"FX9002", b"FX9001"), (b"FX9002", b"FX9999"), (b"T12:", b"T13:")):
        with changed(sheet, read(sheet).replace(a, b)):
            refuses(audit.candidates, folder, receipt, 0, plan, seal, grant, None)
    packet = folder / "packet"
    for path, old, new in [(packet / "weekly-close/current.csv", b"FX9002", b"FX9001"),
                           (packet / "weekly-close/control.json", b"T12:", b"T13:"),
                           (folder / "candidates.csv", b",0,", b",1,")]:
        with changed(path, read(path).replace(old, new)):
            run(base, "score", root, 2)
    run(base, "prepare", root, 2)
    grant_path = temp / "approval.json"
    future = deepcopy(PLAN)
    future["fictional"] = False
    with changed(root / "plan.json", future):
        refuses(audit.protocol, root, None)
        # Protocol validation only. No simulated records are scored as field observations.
        grant = dict(approved=True, consent="ref-1", retention="ref-2", independent_review="ref-3",
                     scope=future["scope"], plan_sha256=audit.digest(read(root / "plan.json")),
                     spreadsheet_sha256={d: audit.digest(read(root / d / "spreadsheet.csv")) for d in DATES})
        write(grant_path, grant)
        assert "separate completed-review reference" in run(base, "score", root, 2, "--approval", grant_path)["next"]
        approved, seal, checked = audit.protocol(root, grant_path)
        refuses(audit.candidates, folder, receipt, 0, approved, seal, checked, None)
        for name, value in (("consent", ""), ("retention", ""), ("independent_review", ""),
                            ("approved", 1), ("plan_sha256", "stale"), ("scope", "other")):
            with changed(grant_path, dict(grant, **{name: value})):
                refuses(audit.protocol, root, grant_path)
    print("Refused altered IDs, clocks, sheets, verdicts, corrections, approval, handoff and timing.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--tools-dir", type=audit.location, default=ROOT.parents[1])
    options = parser.parse_args()
    with TemporaryDirectory(prefix="review-fixture-") as path:
        check(options.tools_dir, Path(path).resolve())
