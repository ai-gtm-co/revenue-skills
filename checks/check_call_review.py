"""Offline regression cases for the one-export call review. All rows are fictional."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import ops
from ops_io import Stop

EXAMPLE = ROOT / "examples/call-review/opportunities.csv"
CUT = "2027-01-15"


def run(*args):
    return ops.run(ops.parser().parse_args(list(map(str, args))))


def cli(code, *args):
    result = subprocess.run([sys.executable, "-I", "-B", "-S", "ops.py", "pipeline", *map(str, args)],
                            cwd=ROOT, capture_output=True)
    assert result.returncode == code and not result.stderr, (result.returncode, result.stdout, result.stderr)
    return json.loads(result.stdout)


def reject(*args):
    try:
        run("pipeline", *args)
    except (Stop, FileExistsError):
        return
    raise AssertionError("Unsafe report accepted")


def save(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerows(rows)


def fixture(folder):
    report = folder / "all.json"
    args = EXAMPLE, "--as-of", CUT
    summary = cli(3, *args, "--out", report)
    preview = run("pipeline", *args)
    assert "--out" in preview["next"] and dict(preview, next=summary["next"]) == summary
    assert all(v not in json.dumps(summary) for v in ("F-101", "Desk-East", "Check scope", "records"))
    assert summary["lifecycle"] == {"open": 7, "won": 1, "unresolved": 1}
    assert summary["issues"]["past_close"] == 3 and summary["issues"]["stale_next_step"] == 1
    assert summary["duplicate_ids"] == summary["conflicting_ids"] == 1 and summary["distinct_ids"] == 8
    assert summary["open_minor"] == {"EUR": 215075, "USD": 450025, "GBP": 12500}
    assert summary["overdue_minor"] == {"EUR": 215075, "USD": 80025} and summary["overdue_unpriced_rows"] == 1
    full = json.loads(report.read_bytes())
    assert full["schema"] == "pipeline-call/1" and full["state"] == "HOLD" and full["as_of"] == CUT
    assert full["authority"] == "none" and full["population"] == "UNVERIFIED"
    assert full["input_sha256"] == sha256(EXAMPLE.read_bytes()).hexdigest()
    records = full["records"]
    assert [r["row"] for r in records] == list(range(2, 11))
    assert all(isinstance(r["issues"], list) and {"owner", "id"} <= r.keys() for r in records)
    assert [r["row"] for r in records if "past_close" in r["issues"]] == [2, 4, 5]
    assert [r["row"] for r in full["repair_queue"]] == [4, 5, 6, 7, 9]
    assert records[6]["issues"] == [] and records[7]["issues"] == ["unmapped_stage"]
    assert records[3]["restriction_evidence"] == {"Do Not Contact": "yes"}
    for name, coverage in full["coverage"].items():
        assert coverage["eligible"] == sum(name in r["eligible"] for r in records)
        assert coverage["eligible"] + coverage["excluded"] == len(records)
    assert full["coverage"]["overdue"]["eligible"] == full["coverage"]["financial"]["eligible"] == 4

    private = folder / "owner.json"
    response = cli(3, *args, "--owner", "Desk-East", "--out", private)
    scoped = json.loads(private.read_bytes())
    assert response["schema"] == "pipeline-owner/1" and [r["row"] for r in scoped["records"]] == [2, 5]
    assert scoped["records"][1]["contact_restriction"] == "restricted"
    for value in ("Desk-West", "F-105", "F-107", "amount", "EUR", "input_sha256", "missing_currency", "Check scope"):
        assert value not in json.dumps([scoped, response])
    for label in ("desk-east", "Unassigned", "Desk", "", "Desk-East "):
        reject(*args, "--owner", label, "--out", folder / "invalid.json")
    reject(*args, "--owner", "Desk-East")
    reject(*args, "--out", ROOT / "review.json")
    reject(*args, "--out", report)
    assert json.loads(report.read_bytes()) == full
    assert cli(2, EXAMPLE, "--as-of", "20270115")["state"] == "INVALID"


def maps(folder):
    source, plan, out = (folder / name for name in ("source.csv", "plan.json", "review.json"))
    rows = [
        ["Record ID", "hubspot_owner_id", "Deal Stage", "Amount", "Close Date", "Next Step", "Next Activity Date"],
        ["001", "Desk-A", "Negotiation", "1,842.55", "12/30/2026", "Scope", "30-12-2026"],
        ["002", "Desk-B", "Proposal", "9,000.00", "01/03/2027", "", "26-01-2027"],
        ["003", "Desk-A", "Closed Lost", "5.00", "12/02/2026", "", ""],
    ]
    save(source, rows)
    args = source, "--as-of", CUT
    assert run("pipeline", *args)["coverage"]["overdue"]["eligible"] == 0
    run("inspect", source, "--target", "pipeline-review", "--plan", plan)
    profile = json.loads(plan.read_bytes())
    assert profile["fields"]["close_date"]["format"] == "mdy"
    assert profile["call_fields"]["next_step_date"]["format"] == "dmy-dash"
    mapped = *args, "--plan", plan
    save(source, [row[::-1] for row in rows])
    review = run("pipeline", *mapped, "--out", out)
    assert review["open_minor"] == review["overdue_minor"] == {}
    assert review["issues"] == {"past_close": 2, "missing_next_step": 1, "stale_next_step": 1, "missing_currency": 2}
    assert review["coverage"]["financial"]["eligible"] == 0 and review["overdue_unpriced_rows"] == 2
    assert json.loads(out.read_bytes())["records"][0]["id"] == "001"
    profile["fields"]["currency"] = {"constant": "EUR", "format": "currency"}
    plan.write_text(json.dumps(profile), encoding="utf-8")
    assert run("pipeline", *mapped)["overdue_minor"] == {"EUR": 1084255}
    save(source, [["Other ID", *rows[0][1:]], *rows[1:]])
    reject(*mapped)
    save(source, rows)
    for field in ("deal_id", "owner", "stage", "close_date", "amount_minor"):
        broken = json.loads(json.dumps(profile))
        broken["fields"][field] = {"constant": "1", "format": broken["fields"][field]["format"]}
        plan.write_text(json.dumps(broken), encoding="utf-8")
        reject(*mapped)

    for i, (amount, calendar, fmt) in enumerate([("1.234,50", "31.12.2026", "major-2-comma"),
                                                 ("1\u202f234.50", "2026/12/31", "major-2-space")]):
        settings = folder / f"local{i}.json"
        save(source, [["Id", "OwnerId", "StageName", "Amount", "CurrencyIsoCode", "CloseDate"],
                      ["09", "West", "Discovery", amount, "EUR", calendar]])
        run("inspect", source, "--target", "pipeline-review", "--plan", settings)
        assert json.loads(settings.read_bytes())["fields"]["amount_minor"]["format"] == fmt
        assert run("pipeline", *args, "--plan", settings)["overdue_minor"] == {"EUR": 123450}


def independent(folder):
    source = folder / "checks.csv"
    args = source, "--as-of", CUT
    headers = ["Id", "OwnerId", "StageName", "Amount", "CurrencyIsoCode", "CloseDate"]
    row = ["Q1", "Pod-H", "Discovery", "45.00", "USD", "2027-01-14"]
    for i, value, code in ((0, "", "missing_deal_id"), (1, "(unassigned)", "missing_owner"),
                           (2, "opaque", "unmapped_stage"), (3, "", "missing_amount_minor"),
                           (4, "JPY", "check_currency"), (4, "XXX", "check_currency"),
                           (5, "2027-01-14T02:00:00", "check_close_date"), (5, "01/02/2027", "check_close_date")):
        edited = row.copy()
        edited[i] = value
        save(source, [headers, edited])
        result = run("pipeline", *args)
        assert result["issues"][code] == 1 and ("past_close" in result["issues"]) == (i in (1, 3, 4))
        assert bool(result["open_minor"]) == (i in (1, 5))
    save(source, [headers + ["Record ID"], row + ["Q2"]])
    assert run("pipeline", *args)["ambiguous_fields"] == ["deal_id"]
    save(source, [headers, row, row])
    duplicate = run("pipeline", *args)
    assert duplicate["issues"] == {"duplicate_id": 2} and not duplicate["open_minor"]
    save(source, [headers + ["IsClosed"], row + ["true"]])
    assert run("pipeline", *args)["issues"] == {"conflicting_stage": 1}
    save(source, [headers + ["Do Not Call", "Email Opt Out", "Consent"], row + ["no", "yes", "granted"]])
    assert run("pipeline", *args)["issues"]["contact_restricted"] == 1
    save(source, [headers + ["Consent"], row + ["unreadable"]])
    assert run("pipeline", *args)["issues"]["check_restriction"] == 1
    save(source, [headers, row, ["Q1", "Pod-X", "Closed Won", *row[3:]]])
    result = run("pipeline", *args)
    assert result["conflicting_ids"] == 1 and result["coverage"]["overdue"]["eligible"] == 0
    reject(*args, "--owner", row[1], "--out", folder / "collision.json")
    save(source, [["Id", "Account Owner ID", *headers[2:]], row])
    assert run("pipeline", *args)["issues"]["missing_owner"] == 1
    save(source, [["Id", "OwnerId", "StageName", "amount_minor", "CurrencyIsoCode", "CloseDate"],
                  ["Q1", "Pod-H", "Open", "750", "JPY", CUT],
                  ["Q2", "Pod-H", "Open", "1234", "KWD", "2027-01-14"]])
    result = run("pipeline", *args)
    assert result["open_minor"] == {"JPY": 750, "KWD": 1234} and result["overdue_minor"] == {"KWD": 1234}
    save(source, [headers, row, ["Q2", "pod-h", *row[2:]]])
    assert run("pipeline", *args)["issues"]["check_owner"] == 2
    reject(*args, "--owner", row[1], "--out", folder / "case.json")
    save(source, [headers, [*row[:-1], CUT]])
    assert cli(0, *args)["state"] == "REVIEW"
    sample = ROOT / "examples/workspace/opportunities.csv"
    result = run("pipeline", sample, "--as-of", "2026-12-01")
    assert result["open_minor"] == {"USD": 3710000, "EUR": 1535000}
    assert result["overdue_minor"] == {"EUR": 895000}


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        fixture(Path(tmp))
        maps(Path(tmp))
        independent(Path(tmp))
    print("Passed pipeline coverage, native exposure, private owner reports and reviewed mapping checks.")
