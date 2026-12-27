"""Offline CLI checks with full, fictional reports from each producer."""
import json
from pathlib import Path
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def run(code, *args):
    p = subprocess.run([sys.executable, "-I", "-B", "-S", "ops.py", *args], cwd=ROOT,
                       capture_output=True, timeout=30)
    assert p.returncode == code and not p.stderr, (p.returncode, p.stdout, p.stderr)
    result = json.loads(p.stdout)
    assert result["authority"] == "none"
    assert result["state"] == {0: "REVIEW", 2: "INVALID", 3: "HOLD", 4: "UNVERIFIED"}[code]
    return result


def view(code, path, *options):
    result = run(code, "task", "--read", path, *options)
    text = json.dumps(result)
    assert all(v not in text for v in ("Desk-East", "Desk-B", "North", "@", "SecretField", "input_sha256"))
    if "--private" not in options:
        assert all(v not in text for v in ("F-101", "0073", "R1", '"id"', '"page"'))
    if code != 2:
        assert result["population"] == "UNVERIFIED"
    return result


def exercise(folder):
    catalog = run(0, "task")
    assert catalog["skills"]["catalog"] == "catalog.json"
    assert len(json.loads((ROOT / "catalog.json").read_bytes())["entries"]) == 121
    assert [t["task"] for t in catalog["tasks"]] == ["pipeline", "inbound", "week"]
    assert [t["task"] for t in run(0, "task", "--search", "LEAD restrictions")["tasks"]] == ["inbound"]
    assert run(0, "task", "--search", "nonexistent")["tasks"] == []
    run(2, "task", "--private")
    private = ("--view", "exceptions", "--private")
    for spec in catalog["tasks"]:
        name = spec["task"]
        code = 4 if name == "week" else 3
        path = folder / (name + ".json")
        command = shlex.split(spec["example"])
        assert command[:6] == ["python", "-I", "-B", "-S", "ops.py", name] and command[-2] == "--out"
        console = run(code, *command[5:-1], path)
        original = path.read_bytes()
        full = json.loads(original)
        executive = view(code, path)
        operator = view(code, path, "--view", "operator")
        assert "detail" not in executive and executive["summary"] == operator["summary"]
        assert executive["source_schema"] == spec["schema"] == console["schema"]
        summary, detail = operator["summary"], operator["detail"]
        if name == "pipeline":
            assert summary["overdue_checked"] == 4 and summary["past_close"] == 3 and summary["overdue_unpriced"] == 1
            assert detail["eligible"]["financial"] == 4 and detail["repair_rows"] == 5
        elif name == "inbound":
            assert summary["needs_check"] == 8 and summary["without_owner"] == 5
            assert detail["listed_with_checks"] == 3 and detail["issues"]["owner_conflict"] == 2
        else:
            assert summary["disappeared"] == 1 and detail["events"]["won"] == 1
        expected = full["changes"] if name == "week" else [r for r in full["records"] if r["issues"]]
        offset, items = 0, []
        while offset is not None:
            page = view(code, path, *private, "--limit", "3", "--offset", str(offset))["page"]
            assert page["total"] == len(expected) and page["offset"] == offset and 0 < len(page["items"]) <= 3
            items.extend(page["items"])
            offset = page["next_offset"]
            assert offset is None or offset == len(items)
        assert [r["id"] for r in items] == [r["id"] for r in expected]
        assert path.read_bytes() == original
        invalid = folder / "invalid.json"
        collection = "changes" if name == "week" else "records"
        for broken in (console, dict(full, schema="SecretField/9"), dict(full, authority="approved"),
                       dict(full, state="REVIEW"), {**full, collection: []}):
            invalid.write_text(json.dumps(broken))
            view(2, invalid)
        if name == "pipeline":
            # Treat saved free text and identifiers as data, even in an otherwise supported report.
            full["next"] = "SecretField"
            full["records"][0]["id"] = "SecretField" * 30
            invalid.write_text(json.dumps(full))
            assert view(3, invalid, "--view", "operator") == operator
            item = view(3, invalid, *private, "--limit", "1")["page"]["items"][0]
            assert item["id"] is None and item["id_withheld"] and item["row"] == 2
            full["records"][0]["issues"].append("SecretField")
            full["issues"]["SecretField"] = 1
            invalid.write_text(json.dumps(full))
            view(2, invalid, "--view", "operator")
    for options in (("--view", "exceptions"), ("--private",), ("--offset", "1"),
                    (*private, "--limit", "51"), (*private, "--limit", "0"), (*private, "--offset", "-1"),
                    (*private, "--offset", "99")):
        view(2, path, *options)
    view(2, ROOT / "catalog.json")
    invalid.write_text('{"schema":"SecretField","schema":"pipeline-week/1"}')
    view(2, invalid)
    owner = folder / "owner.json"
    run(3, "inbound", "examples/standup/leads.csv", "--as-of", "2026-04-09", "--owner", "Desk-B", "--out", owner)
    view(2, owner)


def missing_evidence(folder):
    leads = folder / "leads.csv"
    leads.write_text("Lead ID,Email\nL01,a@example.test\n")
    report = folder / "gaps.json"
    run(3, "inbound", leads, "--as-of", "2026-04-09", "--out", report)
    result = view(3, report, "--view", "operator")
    assert "contact" in result["detail"]["unavailable_fields"] and result["summary"]["restriction_unknown"] == 1
    before = ROOT / "examples/week/before.csv"
    cut = ("--from-date", "2027-01-12", "--as-of", "2027-01-19")
    for code in (0, 3, 4):
        after = folder / "after.csv"
        amount = {0: b"3200.00", 3: b"3100.00", 4: b""}[code]
        after.write_bytes(before.read_bytes().replace(b"3200.00", amount))
        report = folder / f"movement-{code}.json"
        run(code, "week", before, after, *cut, "--out", report)
        result = view(code, report, "--view", "exceptions", "--private")
        assert result["summary"]["money_withheld"] == (code == 4)
        assert result["page"]["total"] == (1 if code == 3 else 0)
        assert result["page"]["next_offset"] is None


with TemporaryDirectory() as tmp:
    exercise(Path(tmp))
    missing_evidence(Path(tmp))
print("Task discovery, private pages, holds, missing evidence and unsupported contracts passed.")
