"""Offline export-receipt, roster and comparative report regressions."""
from argparse import Namespace
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "workflows"))
from intake import comparison
from workspace import workspace

OPENING = "2026-10-09T20:00:00Z"
CUT = "2026-10-16T20:00:00Z"
SCOPE = "private-north"
BOOK = (b"Opportunity ID,OwnerId,StageName,Amount,CurrencyIsoCode,CloseDate\n"
        b"RED-001,R1,proposal,100.00,USD,2026-10-31\n"
        b"BLUE-002,R2,qualified,0.00,USD,2026-10-31\n")
ROSTER = ["BLUE-002", "RED-001"]


def invoke(expected, *argv):
    p = subprocess.run([sys.executable, "-I", "-B", "-S", *argv], cwd=ROOT, capture_output=True,
                       stdin=subprocess.DEVNULL, timeout=30)
    assert p.returncode == expected and not p.stderr, (argv, p.returncode, p.stdout, p.stderr)
    return json.loads(p.stdout)


def save(path, obj):
    path.write_text(json.dumps(obj), encoding="utf-8")
    return sha256(path.read_bytes()).hexdigest()


def check(base):
    exports = base / "exports"
    exports.mkdir()
    source = exports / "opportunities.csv"
    source.write_bytes(BOOK)
    receipt = base / "independent.json"
    evidence = dict(schema="export-receipt/1", basis="independent_export", job="job-now", scope=SCOPE,
                    cut=CUT, captured_at=CUT, expected_pages=2, received_pages=[2, 1],
                    files={source.name: sha256(BOOK).hexdigest()}, deal_ids=ROSTER)
    previous = base / "previous"
    fresh = base / "fresh"
    current = ["gtm.py", "workspace", exports, "--at", CUT]
    controlled = ["--receipt", receipt, "--job", "job-now", "--scope", SCOPE]
    save(receipt, dict(evidence, job="job-before", cut=OPENING, captured_at=OPENING))
    invoke(0, "gtm.py", "workspace", exports, "--at", OPENING, "--out", previous,
           "--receipt", receipt, "--job", "job-before", "--scope", SCOPE)
    plan = previous / "plan.json"
    replay = base / "replay"
    summary = invoke(4, *current, *controlled, "--plan", plan, "--prepare", "all", "--out", replay)
    assert {"STALE_CAPTURE", "CUT_MISMATCH", "JOB_MISMATCH"} <= set(summary["intake"]["reasons"])
    assert not (replay / "inputs").exists() and comparison(replay, previous)
    plain = base / "plain"
    assert invoke(0, *current, "--plan", plan, "--out", plain)["intake"]["state"] == "UNAUTHENTICATED"
    assert "identical" in str(comparison(plain, previous))
    # Recreate the old workspace/1 without receipt metadata.
    manifest = json.loads((plain / "manifest.json").read_bytes())
    report = json.loads((plain / "report.json").read_bytes())
    report.pop("intake")
    manifest["files"]["report.json"] = save(plain / "report.json", report)
    save(plain / "manifest.json", manifest)
    assert comparison(plain, previous)
    pin = save(receipt, evidence)
    result = invoke(0, *current, *controlled, "--plan", plan, "--receipt-sha256", pin, "--out", fresh)
    assert result["intake"]["state"] == "CHECKED" and comparison(fresh, previous) == []
    assert comparison(previous, fresh)
    overlap = base / "overlap"
    later = "2026-10-09T20:10:00Z"
    save(receipt, dict(evidence, cut=later, captured_at=OPENING))
    workspace(Namespace(folder=exports, at=later, out=overlap, plan=plan, prepare=None, receipt=receipt,
                        job="job-now", scope=SCOPE))
    assert "capture must follow" in str(comparison(overlap, previous))
    for bad in (dict(scope="other"), dict(job="job-before")):
        save(receipt, dict(evidence, **bad))
        target = base / next(iter(bad))
        workspace(Namespace(folder=exports, at=CUT, out=target, plan=None, prepare=None, receipt=receipt,
                            job=bad.get("job", "job-now"), scope=bad.get("scope", SCOPE)))
        assert comparison(target, previous)
    for index, (reason, changed) in enumerate((
            ("SCOPE_MISMATCH", dict(scope="other")), ("JOB_MISMATCH", dict(job="other")),
            ("CUT_MISMATCH", dict(cut=OPENING)), ("STALE_CAPTURE", dict(captured_at=OPENING)),
            ("CAPTURE_AFTER_CUT", dict(captured_at="2026-10-16T20:00:01Z")),
            ("INCOMPLETE_PAGES", dict(received_pages=[1, 1])),
            ("INCOMPLETE_PAGES", dict(received_pages=[2])),
            ("FILE_HASH_MISMATCH", dict(files={source.name: "f" * 64})),
            ("FILE_SET_MISMATCH", dict(files={})), ("MISSING_IDS", dict(deal_ids=ROSTER + ["ABSENT"])),
            ("DUPLICATE_ROSTER_IDS", dict(deal_ids=ROSTER + ROSTER)))):
        save(receipt, dict(evidence, **changed))
        target = base / f"held-{index}"
        result = workspace(Namespace(folder=exports, at=CUT, out=target, plan=plan, prepare=None,
                                     receipt=receipt, scope=SCOPE, job="job-now"))
        assert result["state"] == "UNVERIFIED" and reason in result["intake"]["reasons"]
        assert comparison(target, previous)
    bad = base / "invalid"
    for variant in (dict(received_pages=[True, 2]), dict(job=" "), dict(basis="self"),
                    dict(captured_at=CUT[:-1]), dict(deal_ids=[123]), dict(deal_ids=None)):
        save(receipt, dict(evidence, **variant))
        invoke(2, *current, *controlled, "--out", bad)
    receipt.write_bytes(b'{"schema":0,"schema":1}')
    invoke(2, *current, *controlled, "--out", bad)
    save(receipt, evidence)
    invoke(2, *current, *controlled, "--receipt-sha256", "0" * 64, "--out", bad)
    invoke(2, *current, "--receipt", receipt, "--out", bad)
    edited = json.loads(plan.read_bytes())
    edited["files"][source.name]["fields"]["deal_id"]["lookup"] = {v: v for v in ROSTER}
    save(base / "edited.json", edited)
    invoke(2, *current, *controlled, "--plan", base / "edited.json", "--out", bad)
    assert not bad.exists()

    for n, replacement in enumerate((b"FOREIGN-003", b"RED-001", b"")):
        data = BOOK.replace(b"BLUE-002", replacement)
        source.write_bytes(data)
        save(receipt, dict(evidence, files={source.name: sha256(data).hexdigest()}))
        target = base / f"replacement-{n}"
        result = invoke(4, *current, *controlled, "--plan", plan, "--out", target)
        counts = result["intake"]["counts"]
        assert counts["missing"] == 1 and counts["extra"] == int(bool(replacement))
        assert counts["duplicate_rows"] == (2 if n == 1 else 0) and counts["blank"] == int(n == 2)
        details = json.loads((target / "intake-exceptions.json").read_bytes())
        assert details["missing"] == {"BLUE-002": 1} and not any(k in str(result) for k in ROSTER)
        assert comparison(target, previous)

    for cut, code in ((fresh, 0), (plain, 4), (replay, 4), (base / "replacement-0", 4)):
        for role in ("finance", "cro"):
            out = base / (cut.name + role + ".json")
            invoke(code, "gtm.py", "report", cut, "--prior", previous, "--role", role, "--out", out)
            body = out.read_text(encoding="utf-8")
            assert not any(k in body for k in [*ROSTER, "FOREIGN-003", SCOPE, "job-now", pin, source.name])
            assert json.loads(body)["state"] == ("REVIEW" if code == 0 else "UNVERIFIED")
    seller = base / "seller.html"
    invoke(4, "gtm.py", "report", base / "replacement-0", "--prior", previous, "--role", "seller",
           "--owner", "R1", "--through", "2026-10-19", "--out", seller)
    body = seller.read_text(encoding="utf-8")
    assert not any(k in body for k in ["BLUE-002", "FOREIGN-003", SCOPE, "job-now", pin, source.name])
    (fresh / "receipt.json").write_bytes(b"{}")
    assert comparison(fresh, previous)
    invoke(2, "gtm.py", "report", fresh, "--role", "finance", "--prior", previous, "--out", bad)
    assert not bad.exists()

    source.write_bytes(BOOK)
    totals = dict(schema="report-counts/1", basis="separate_report", scope=SCOPE, as_of=CUT[:10],
                  expected_pages=1, received_pages=1, rows=2, totals={"USD": "100.00"})
    triage = ["ops.py", "triage", source, "--scope", SCOPE, "--as-of", CUT[:10], "--control", receipt]
    save(receipt, totals)
    assert invoke(0, *triage)["coverage"]["control"]["identity"] == "UNCHECKED"
    assert invoke(4, *triage, "--strict")["coverage"]["signoff"] is False
    save(receipt, dict(totals, deal_ids=ROSTER))
    assert invoke(0, *triage, "--strict")["coverage"]["control"]["identity"] == "MATCH"
    source.write_bytes(BOOK.replace(b"BLUE-002", b"FOREIGN-003"))
    assert invoke(4, *triage, "--strict")["coverage"]["control"]["reasons"] == ["deal_ids"]


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        check(Path(tmp).resolve())
    print("Passed receipt, stale replay, roster, plan, pin and comparative report checks.")
