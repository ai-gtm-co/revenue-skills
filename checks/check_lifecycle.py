"""Reconcile closure and outcome flag pairs with the seller queue."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    done = subprocess.run([sys.executable, "-I", "-B", "-S", *map(str, args)],
                          cwd=ROOT, capture_output=True, check=False)
    assert done.returncode in (0, 3), (done.stdout, done.stderr)
    return json.loads(done.stdout)


def check():
    with TemporaryDirectory() as private:
        base = Path(private)
        source = base / "exports"
        source.mkdir()
        file = source / "deals.csv"
        for case, flags, stages in (
            ("sf", ["IsClosed"], [("Closed Lost - No Budget", 1), ("Disqualified", 1),
                                   ("Closed/Won", 1), ("Closed Won (Renewal)", 1), ("Proposal", 0)]),
            ("hs", ["Is Closed Won", "Is closed lost"], [("Renewal signed", 1, 0),
                                                          ("No budget", 0, 1), ("Proposal", 0, 0)]),
            ("unknown", [], [("Negotiating elsewhere",), ("Proposal",)]),
            ("conflict", ["IsClosed", "IsWon"], [("Closed Won", 0, 1), ("Proposal", 0, 0)]),
        ):
            with file.open("w", newline="", encoding="utf-8") as fp:
                writer = csv.writer(fp)
                writer.writerow(["Opportunity ID", "OwnerId", "StageName", "Amount", "CurrencyIsoCode", "CloseDate", *flags])
                for i, (stage, *values) in enumerate(stages):
                    writer.writerow([f"D{i}", "S1", stage, "12500.00", "USD", "2026-12-01", *values])
            result = run("ops.py", "triage", file, "--as-of", "2026-12-20")
            assert result["issues"].get("past_close") == 1, (case, result)
            dest = base / case
            report = run("gtm.py", "workspace", source, "--at", "2026-12-20T09:00:00-06:00", "--out", dest)
            deals = json.loads((dest / "context.json").read_bytes())["records"]["deals"]
            assert [k for k, v in deals.items() if not v["finished"]] == [f"D{len(stages)-1}"]
            assert report["issues"] == int(case in ("conflict", "unknown"))
            if case == "unknown":
                assert result["issues"]["unmapped_stage"] == 1
                plan = base / "map.json"
                run("ops.py", "inspect", file, "--target", "pipeline-review", "--plan", plan)
                profile = json.loads(plan.read_bytes())
                profile["lifecycle"]["pipelines"][""]["Negotiating elsewhere"] = "lost"
                plan.write_text(json.dumps(profile), encoding="utf-8")
                reviewed = run("ops.py", "triage", file, "--plan", plan, "--as-of", "2026-12-20")
                assert reviewed["issues"] == {"past_close": 1}
            if case == "conflict":
                assert result["issues"]["conflicting_stage"] == 1


if __name__ == "__main__":
    check()
    print("Lifecycle checks passed.")
