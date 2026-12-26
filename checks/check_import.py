"""Exercise a grouped report and, when available, the pinned Weekly Close checkout."""
import csv
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def run(*args, codes=(0, 3)):
    result = subprocess.run([sys.executable, "-I", "-B", "-S", *map(str, args)], cwd=ROOT, capture_output=True)
    assert result.returncode in codes, (args[:2], result.stdout, result.stderr)
    return json.loads(result.stdout)


def check():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        source, settings = root / "deals.csv", root / "plan.json"
        with source.open("w", newline="", encoding="utf-8") as stream:
            w = csv.writer(stream)
            w.writerow(["Opportunity ID", "OwnerId", "StageName", "Amount", "CurrencyIsoCode", "CloseDate"])
            for n in range(60):
                w.writerow([f"D{n}", "S1", "Proposal", "12,500.00", "USD", "12/19/2026"])
            w.writerow(["Grand Total", "750,000.00"])
        proposal = run("ops.py", "inspect", source, "--target", "pipeline-review", "--plan", settings)
        assert proposal["column_review"]["amount_minor"]["suggested"] == "major-2-grouped"
        assert proposal["column_review"]["close_date"]["suggested"] == "mdy"
        review = run("ops.py", "triage", source, "--as-of", "2026-12-10", "--plan", settings)
        assert review["rows"] == 60 and review["excluded_footer"] == "grand_total" and review["flagged_rows"] == 0
        original = source.read_bytes()
        source.write_bytes(original.replace(b"12/19/", b"10/11/"))
        hints = run("ops.py", "inspect", source, "--target", "pipeline-review")["column_review"]
        assert hints["close_date"]["review"] == "ambiguous"
        source.write_bytes(original + b"X,extra\n")
        run("ops.py", "inspect", source, "--target", "pipeline-review", codes=(2,))
        print("Report and ambiguity checks passed.")
        sibling = ROOT.parent / "weekly-close"
        if "--connected" not in sys.argv:
            return
        packet = root / "exports" / sibling.name
        packet.mkdir(parents=True)
        inputs = json.loads((sibling / "workflow.json").read_bytes())["inputs"]
        for name, path in inputs.items():
            (packet / name).write_bytes((sibling / path).read_bytes())
        current = packet / "current.csv"
        current.write_bytes(current.read_bytes().replace(b"deal_id", b"Opportunity ID", 1))
        profile = run(sibling / "agent.py", "map", packet)
        assert profile["tables"]["current.csv"]["fields"]["deal_id"] == "Opportunity ID"
        profile["approved"] = True
        path = root / "weekly-map.json"
        path.write_text(json.dumps(profile), encoding="utf-8")
        assert not run(sibling / "agent.py", "preflight", packet, "--map", path)["issues"]
        first, staged, out = root / "first", root / "staged", root / "out"
        make = ("gtm.py", "workspace", packet.parent, "--packet-map", path, "--at", "2026-12-20T10:00:00-06:00")
        assert not run(*make, "--out", first)["issues"]
        run(*make, "--plan", first / "plan.json", "--prepare", "weekly-close", "--out", staged)
        review = run("gtm.py", "run-all", staged, "--only", "weekly-close", "--out", out)
        assert review["checks"]["weekly-close"] == "HOLD"
        receipt = json.loads((out / "run.json").read_bytes())["checks"]["weekly-close"]
        assert receipt["inputs"]["@mapping"] == receipt["receipt"]["mapping_sha256"]
        (staged / "weekly-close.columns.json").write_bytes(path.read_bytes() + b" ")
        changed = run("gtm.py", "run-all", staged, "--only", "weekly-close", "--out", root / "changed", codes=(4,))
        assert changed["checks"]["weekly-close"] == "UNVERIFIED"
        current.write_bytes(current.read_bytes().replace(b"Opportunity ID", b"Opp"))
        run(*make, "--plan", first / "plan.json", "--out", root / "drift", codes=(2,))
        print("Mapped packet, receipt and drift checks passed.")


if __name__ == "__main__":
    check()
