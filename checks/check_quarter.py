"""Exercise the complete local package and its refusal paths in fresh storage."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]
HUB = Path("ai-gtm-co/revenue-skills")
INDEX = HUB / "examples/quarter/manifest.json"


def run(root, *args, reject=False):
    command = [sys.executable, "-I", "-B", "-S", HUB / "quarter.py", *args]
    result = subprocess.run(command, cwd=root, timeout=90, capture_output=True)
    if reject:
        assert result.returncode == 2 and not result.stdout, result.stdout
        return
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test(root):
    first, second = root / "one.zip", root / "two.zip"
    receipt = run(ROOT, "--package", first)
    assert receipt == run(ROOT, "--package", second)
    assert first.read_bytes() == second.read_bytes()
    assert sha256(first.read_bytes()).hexdigest() == receipt["archive_sha256"]
    run(ROOT, "--package", first, reject=True)
    extracted = root / "empty"
    with ZipFile(first) as archive:
        manifest = json.loads(archive.read(INDEX.as_posix()))
        assert len(manifest["products"]) == 10
        allowed = {INDEX.as_posix(), manifest["runner"]}
        for project, edition in manifest["products"].items():
            assert "LICENSE" in edition["files"]
            for name, digest in edition["files"].items():
                key = project + "/" + name
                assert sha256(archive.read(key)).hexdigest() == digest
                allowed.add(key)
        assert archive.namelist() == sorted(allowed)
        archive.extractall(extracted)
    result = run(extracted, "--json")
    assert result == run(ROOT, "--json")
    weeks = result["snapshots"]
    assert len(weeks) == 13 and result["usability"] == "unverified"
    previous = None
    for n, row in enumerate(weeks, 1):
        summary = row.pop("summary")
        assert row["case_id"] == "R-17" and summary["id"] == f"W{n:02}"
        assert summary["state"] == ("REVIEW" if n < 4 else "HOLD")
        assert summary["operator"] == ("operator-1" if n < 7 else "operator-2")
        assert summary["reviewer"] == ("desk-a" if n < 8 else "desk-b")
        assert row["previous_sha256"] == previous
        previous = sha256(json.dumps(row, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        assert previous == summary["evidence_sha256"]
    assert weeks[1]["results"]["crm_diff"][0]["rule"] == "alias"
    assert all(w["marketing"] == "opt-out" for w in weeks[2:])
    assert all(w["views"]["seller-a"]["rows"][0]["marketing"] == "opt-out" for w in weeks[2:])
    assert all("opt-out" not in json.dumps(w["views"]["seller-b"]) for w in weeks)
    oldest = weeks[6]["views"]["manager"]["oldest"]
    assert (oldest["source"], oldest["age_days"]) == ("W04/R-17/missing-page/page-2", 21)
    revision = weeks[7]["results"]
    assert len(revision["recovered_pages"]) == 4
    assert revision["approval_graph"]["events"][1]["reopened"] == ["pricing", "terms"]
    assert revision["sales_claim_checker"]["work"][0]["action"] == "REWRITE"
    assert revision["deal_desk"]["trials"][-1]["frontier"] == []
    assert weeks[8]["results"]["past_due"] == "2027-03-02"
    plans = weeks[10]["results"]["lead_routing"]["plans"]
    assert [plans[p]["base"]["minutes"] for p in ("stable", "unstable")] == [495, 335]
    audit = weeks[11]["results"]["delivery_recovery"]["audit"]
    assert audit["state"] == "confirmed" and audit["provider"]["attempts"] == audit["provider"]["effects"] == 1
    before, after = (result["comparison"][k] for k in ("before", "after"))
    assert before == weeks[-1]["results"]["forecast"] and before["forecast_sha256"] == after["forecast_sha256"]
    assert before["hits"] == 1 and after["hits"] == 0 and before["scored"] == after["scored"] == 1
    assert after["outstanding"] == ["R-09", "R-31"] and after["policy_exceptions"] == ["R-21"]
    for owner, forbidden in (("seller-a", ("seller-b", "R-09")), ("seller-b", ("seller-a", "R-17"))):
        scoped = run(extracted, "--week", "7", "--role", "seller", "--seller", owner)
        assert scoped == weeks[6]["views"][owner]
        assert all(token not in json.dumps(w["views"][owner]) for w in weeks for token in forbidden)
    for args in (("--week", "7", "--role", "seller"), ("--week", "14"), ("--json", "--seller", "seller-a"),
                 ("--week", "7", "--role", "seller", "--seller", "other")):
        run(extracted, *args, reject=True)
    for name in (INDEX, HUB / "examples/quarter/register.json", Path("ai-gtm-co/weekly-close/quarter_views.py"),
                 Path("MotiveGraph/approval-graph/examples/consent.json")):
        target = extracted / name
        raw = target.read_bytes()
        target.write_bytes(raw + b" ")
        run(extracted, "--json", reject=True)
        target.write_bytes(raw)
    (extracted / "samuelgtm/lead-routing/simulate.py").unlink()
    missing = root / "missing.zip"
    run(extracted, "--package", missing, reject=True)
    assert not missing.exists()
    return receipt


if __name__ == "__main__":
    start = perf_counter()
    with TemporaryDirectory() as folder:
        receipt = test(Path(folder))
    print(json.dumps(dict(**receipt, machine_suite_seconds=round(perf_counter()-start, 3), human_times=None)))
