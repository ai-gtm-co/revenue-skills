"""Offline checks for a raw inbound export and isolated owner views."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples" / "standup"
FIRST = EXAMPLES / "leads.csv"
CUT = "2026-04-09"
PRIVATE = ("Desk-A", "Desk-B", "0072", "0073", "0074", "@", "supplies", "Catalog", "Email Opt Out", "SecretField")


def invoke(code, source, *args, cut=CUT):
    p = subprocess.run([sys.executable, "-I", "-B", "-S", "ops.py", "inbound", source, "--as-of", cut, *args],
                       cwd=ROOT, capture_output=True, stdin=subprocess.DEVNULL, timeout=30)
    assert p.returncode == code and not p.stderr, (p.returncode, p.stdout, p.stderr)
    assert not any(s.encode() in p.stdout for s in PRIVATE)
    result = json.loads(p.stdout)
    assert result["authority"] == "none" and result["state"] == {0: "REVIEW", 2: "INVALID", 3: "HOLD"}[code]
    assert not ({"records", "owner", "input_sha256", "fields"} & result.keys())
    return result


def check_queue(base):
    raw = FIRST.read_bytes()
    summary = invoke(3, FIRST)
    assert summary["coverage"] == dict(rows=12, clear_for_review=4, needs_check=8, listed_with_checks=3,
                                       without_owner=5, population="UNVERIFIED", new_assignments=0)
    out = base / "all.json"
    assert invoke(3, FIRST, "--out", out) == summary
    saved = out.read_bytes()
    full = json.loads(saved)
    assert full["input_sha256"] == sha256(raw).hexdigest() and raw == FIRST.read_bytes()
    assert full["schema"] == "inbound-standup/1" and full["as_of"] == CUT
    assert summary.items() <= full.items() and full["steps"].keys() == full["issues"].keys()
    assert len(full["records"]) == 12
    rows = {r["row"]: r for r in full["records"]}
    assert set(rows) == set(range(2, 14))
    assert all(r["state"] == ("HOLD" if r["issues"] else "REVIEW") for r in rows.values())
    assert [r["id"] for r in full["records"][8:]] == ["0079", "0082", "0072", "0076"]
    assert rows[2]["evidence"]["request"] == "Catalog, spring"
    assert rows[3]["issues"] == ["contact_restricted"]
    assert rows[3]["evidence"]["contact"] == {"Contact Status": "OK", "Email Opt Out": "yes"}
    for n in (4, 7):
        assert not rows[n]["owner"] and {"duplicate_id", "owner_conflict", "id_conflict"} <= set(rows[n]["issues"])
    assert rows[4]["contact_restriction"] == "unknown" and rows[7]["contact_restriction"] == "restricted"
    assert "contact_restricted" in rows[7]["issues"]
    assert rows[8]["owner"] == "Desk-A" and rows[8]["issues"] == ["missing_region"]
    assert all("email_collision" in rows[n]["issues"] for n in (5, 9))
    assert "check_arrival" in rows[9]["issues"] and not rows[5]["owner"]
    assert rows[11]["id"] == rows[11]["owner"] == "" and rows[11]["evidence"]["owner"] == "Desk-B"
    assert "check_contact" in rows[12]["issues"]
    invoke(2, FIRST, "--out", out)
    assert out.read_bytes() == saved
    invoke(2, FIRST, "--out", ROOT / "standup-output.json")
    invoke(2, FIRST, "--out", base / "unsafe.csv")
    for cut in ("20260409", "2026-02-29", "2026-W15-4"):
        invoke(2, FIRST, cut=cut)

    view = base / "view.json"
    invoke(2, FIRST, "--owner", "Desk-A")
    for owner in ("", "Unassigned", "desk-b", "Desk-B ", "Desk", "*"):
        invoke(2, FIRST, "--owner", owner, "--out", view)
        assert not view.exists()
    report = invoke(3, FIRST, "--owner", "Desk-B", "--out", view)
    private = json.loads(view.read_bytes())
    assert report["coverage"]["rows"] == 3 and report["coverage"]["needs_check"] == 1
    assert private["schema"] == "inbound-owner/1" and private["owner"] == "Desk-B"
    assert {r["id"] for r in private["records"]} == {"0072", "0076", "0078"}
    assert "email_collision" in private["records"][0]["issues"]
    assert private["records"][0]["contact_restriction"] == "unknown"
    assert not {"input_sha256", "fields", "unmapped_columns"} & private.keys()
    assert all(set(r) == {"id", "owner", "row", "state", "issues", "contact_restriction"}
               and r["owner"] == "Desk-B" for r in private["records"])
    assert not any(k in str(private) for k in ("Desk-A", "0074", "0075", "contact_restricted", "@", "Catalog"))
    later = base / "later.json"
    second = invoke(3, EXAMPLES / "next.csv", "--out", later, cut="2026-04-10")
    assert second["coverage"]["clear_for_review"] == 4 and second["coverage"]["without_owner"] == 4
    current = {r["id"]: r for r in json.loads(later.read_bytes())["records"]}
    assert current["0082"]["issues"] == ["contact_restricted"] and not current["0077"]["issues"]
    assert current["0075"]["owner"] == "Desk-A" and current["0075"]["issues"] == ["email_collision"]


def check_inputs(base):
    source = base / "raw.csv"
    header = ["Record ID", "Assigned To", "Email Address", "Received At", "Province", "Contact Status"]
    clean = ["0001", "Desk-A", "desk@nest.example", "2026-04-09T13:16:00+01:00", "BC", "OK"]

    def save(columns, *rows):
        with source.open("w", encoding="utf-8-sig", newline="") as stream:
            csv.writer(stream).writerows([columns, *rows])

    save(header, clean)
    assert invoke(0, source)["coverage"]["clear_for_review"] == 1
    save(header, clean, clean)
    repeated = invoke(3, source)["issues"]
    assert repeated == {"duplicate_id": 2, "email_collision": 2}
    save(header + ["Lead Owner"], clean + ["Desk-B"])
    invoke(2, source)
    save(header, clean[:-1])
    invoke(2, source)
    save(header)
    invoke(2, source)
    save(["lead_ref", "owner", "email", "arrived"], clean[:4])
    assert invoke(3, source)["issues"] == {"missing_contact": 1, "missing_region": 1}
    save(header + ["SecretField"], clean + ["do not contact"])
    assert invoke(3, source)["issues"] == {"unmapped_columns": 1}

    aliases = ["Do Not Contact", "Do_not_email", "DNC", "opted_out", "HasOptedOutOfEmail", "Unsubscribed",
               "Email Opt-Out", "Suppressed", "Do not call", "Opt Out", "hs_email_optout"]
    flags = ["no"] * len(aliases)
    cases = []
    for n in range(len(aliases)):
        values = flags.copy()
        values[n] = ("true", "YES", "1")[n % 3]
        cases.append([str(n + 100), *clean[1:], *values, "true"])
    cases.append(["200", *clean[1:], *flags, "false"])
    cases.append(["201", *clean[1:], *flags, "uncertain"])
    save(header + aliases + ["Contact Allowed"], *cases)
    held = invoke(3, source)["issues"]
    assert held["contact_restricted"] == len(aliases) + 1 and held["check_contact"] == 1

    invalid = ["yesterday", "2026-04-09", "2026-04-09T08:00:00", "2026-04-09T08:00:00-00:00",
               "2026-04-09T00:00:00+01:65", "2026-02-30T10:00Z"]
    placeholders = ["(Unassigned)", "No owner", "N/A", "TBD", "-", "NULL"]
    save(header, *[[str(n), value, clean[2], invalid[n], "BC", "OK"] for n, value in enumerate(placeholders)],
         [" 0072 ", "Desk-A", "", "2026-04-10T00:00:00Z", "BC", "OK"])
    held = invoke(3, source)["issues"]
    assert held["missing_owner"] == held["check_arrival"] == len(invalid)
    assert held["future_arrival"] == held["check_id"] == held["check_email"] == 1


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        check_queue(Path(tmp))
        check_inputs(Path(tmp))
    print("Inbound standup checks passed.")
