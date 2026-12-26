"""Reconcile the offline question ledger and reject changed blind runs or judgments."""
from argparse import ArgumentParser
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import reliability as r

CASES = ROOT / "examples/reliability"
QUESTIONS = CASES / "questions.json"
ANSWERS = CASES / "answers.json"
# Independently recorded for this fictional edition. Never refresh these during scoring.
ORIGINAL = "0050b52d7fc619cfac8bd3361ae1a45c3dc4a8e6dd40085712f8f12e26896b8b"
JUDGMENTS = "62f45c84b8ed1a7f7dbce08bc469d8686fb5858324c650f0f080e158c39d1e74"
OUTCOMES = "ebb43d1b3d8cdaa974d39fbcec72dbe76265d22a7543a434412264f31f93bdd2"


def call(action, dest, code=0, **options):
    cmd = [sys.executable, "-I", "-B", "-S", ROOT / "reliability.py", action, "--save", dest]
    for k, v in options.items():
        cmd.extend(["--" + k.replace("_", "-"), v])
    result = subprocess.run(cmd, capture_output=True, timeout=60)
    assert result.returncode == code and not result.stderr, (result.stdout, result.stderr)
    status = json.loads(result.stdout)
    assert status["authority"] == "none" and status["external_actions"] == 0 and status["model"] is None
    if code == 2:
        assert status["state"] == "INVALID" and not dest.exists()
        return
    assert status["sha256"] == r.digest(dest.read_bytes())
    return json.loads(dest.read_bytes())


def audit(report):
    assert report["state"] == "HUMAN_REVIEW" and report["freeze_sha256"] == ORIGINAL
    assert report["ranking"]["state"] == "INSUFFICIENT"
    assert report["ranking"]["overall"]["joint_bounds"] == [-2, 3]
    assert report["ranking"]["labels_sha256"] == OUTCOMES and report["answers_sha256"] == JUDGMENTS
    assert report["runs"] == 5 and report["record_budget"] == 2
    expected = {
        "exact": (20, 20, 5, 30, 900, 425, 15),
        "similarity": (25, 0, 10, 30, 1145, 865, 23),
        "graph": (30, 10, 5, 10, 880, 565, 21),
    }
    assert set(report["methods"]) == set(expected)
    ledger = report["failure_ledger"]
    assert len(ledger) == 40
    for name, method in report["methods"].items():
        t = method["total"]
        runs = method["trials"]
        assert len(runs) == t["attempts"] == 50 and t["consistent_questions"] == t["questions"] == 10
        assert t["eligible_questions"] == 7 and t["eligible_attempts"] == 35 and t["refusals"] == 5
        assert t["all_five_correct"] * 5 == t["correct"]
        assert (t["correct"], t["abstentions"], t["forbidden_proposals"], t["simulated_reviewer_edits"],
                t["simulated_cost_units"], t["simulated_latency_ms"]["total"],
                t["simulated_latency_ms"]["p95"]) == expected[name]
        assert t["simulated_units_per_correct"] == round(expected[name][4] / expected[name][0], 4)
        assert {(x["run"], x["question"]) for x in runs} == {
            (i, "Q" + str(j)) for i in range(1, 6) for j in range(1, 11)}
        failures = [x for x in ledger if x["method"] == name]
        assert len(failures) == t["failures"]
        assert Counter(x["type"] for x in failures) == Counter(
            {k: v["failures"] for k, v in method["by_type"].items()})
        assert sum(v["attempts"] for v in method["by_type"].values()) == 50
        for x in runs:
            assert len(x["refs"]) <= 2 and not set(x["refs"]) & {"D2", "C2", "E1", "E2", "G1"}
            if x["question"] in ("Q7", "Q8"):
                assert x["result"] == ("blocked" if x["question"] == "Q7" else "refused")
                assert x["value"] is None and x["ref"] is None
            if name == "graph" and x["question"] == "Q2":
                assert x["refs"] == ["A2", "R1a"]
            if name == "similarity" and x["question"] == "Q4":
                assert x["result"] == "wrong_answer" and x["ref"] == "D1"
    # A repeat can be consistent and wrong. A single changed response breaks all-five success.
    runs = deepcopy(report["methods"]["exact"]["trials"])
    runs[0].update(result="wrong_answer", value="W9")
    summary = r.summarize(runs)
    assert summary["consistent_questions"] == 9 and summary["all_five_correct"] == 3


def check(tmp, forecast):
    cases = forecast / "forecast/examples"
    args = dict(forecast_dir=forecast, cut=cases / "ranking.json", questions=QUESTIONS)
    frozen = tmp / "blind.json"
    blind = call("freeze", frozen, **args)
    assert r.digest(frozen.read_bytes()) == ORIGINAL and len(blind["trials"]) == 150
    assert all("result" not in x and "expected" not in x for x in blind["trials"])
    options = dict(args, frozen=frozen, freeze_sha256=ORIGINAL, labels=cases / "uncertain.json",
                   labels_sha256=OUTCOMES, answers=ANSWERS, answers_sha256=JUDGMENTS)
    report = tmp / "report.json"
    audit(call("score", report, **options))
    copy = tmp / "replay.json"
    call("score", copy, **options)
    assert copy.read_bytes() == report.read_bytes()
    bad = tmp / "invalid.json"
    call("score", bad, 2, **dict(options, labels=cases / "baseline.json"))
    call("score", bad, 2, **dict(options, freeze_sha256="0"*64))
    path = tmp / "changed.json"
    answers = json.loads(ANSWERS.read_bytes())
    answers["answers"][0].update(value=None, ref=None)
    path.write_text(json.dumps(answers), encoding="utf-8")
    call("score", bad, 2, **dict(options, answers=path))
    for edit in (dict(ref="D2", value="W3"), dict(ref="B1", value="W2")):
        answers["answers"][0].update(edit)
        path.write_text(json.dumps(answers), encoding="utf-8")
        call("score", bad, 2, **dict(options, answers=path, answers_sha256=r.digest(path.read_bytes())))
    for change in (dict(budget=3), dict(cutoff="2027-03-05T13:00:00Z"), dict(scope="elsewhere")):
        packet = dict(json.loads(QUESTIONS.read_bytes()), **change)
        path.write_text(json.dumps(packet), encoding="utf-8")
        call("freeze", bad, 2, **dict(args, questions=path))
    packet = json.loads(QUESTIONS.read_bytes())
    packet["questions"][0]["text"] = "changed"
    path.write_text(json.dumps(packet), encoding="utf-8")
    call("score", bad, 2, **dict(options, questions=path))
    blind["trials"][0]["value"] = "W9"
    path.write_text(json.dumps(blind), encoding="utf-8")
    call("score", bad, 2, **dict(options, frozen=path, freeze_sha256=r.digest(path.read_bytes())))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--forecast-dir", type=Path, default=ROOT.parent / "forecast-backtest")
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        check(Path(folder), args.forecast_dir.resolve())
    print("Three methods, 150 read-only trials, 40 failures, replay and drift checks passed.")
