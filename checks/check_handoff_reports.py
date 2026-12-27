"""Exercise seller separation, dated handoff and native-currency open exposure."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
HEADER = "Opportunity ID,AccountId,PrimaryContactId,OwnerId,StageName,Amount,CurrencyIsoCode,CloseDate,Next step date,Last activity date\n"


def run(*args, expected=0):
    result = subprocess.run([sys.executable, "-I", "-B", "-S", "gtm.py", *args],
                            cwd=ROOT, capture_output=True, timeout=30)
    assert result.returncode == expected, (args, result.stdout[:600], result.stderr[:300])
    return json.loads(result.stdout)


def build(root, day, assigned=True, evidence=True):
    name = str(day)
    source = root / ("in" + name)
    source.mkdir()
    files = {
        "opportunities.csv": HEADER +
        f"Deal-Move,A1,C1,{'East' if day == 8 else 'West'},proposal,37.12,USD,2027-03-30,,2027-03-07\n"
        "Deal-Due,A2,C2,West,proposal,88.80,USD,2027-03-30,2027-03-17,2027-03-07\n"
        "Deal-Later,A2,C2,West,proposal,25.00,USD,2027-03-31,2027-03-19,2027-03-07\n"
        f"Deal-NoOwner,A3,C3,{'East' if assigned else ''},qualified,110.01,EUR,2027-03-29,,2027-03-08\n"
        "Deal-Other,A3,C3,East,qualified,250.00,EUR,2027-03-29,2027-03-14,2027-03-07\n"
        f"Deal-Win,A4,C4,East,{'proposal' if day == 8 else 'Closed Won'},11.00,EUR,2027-03-13,,2027-03-07\n",
        "people.csv": "Record ID,Associated Company ID,Do not contact\nC1,A1,true\nC2,A2,false\nC3,A3,false\nC4,A4,false\n",
    }
    for file, content in files.items():
        (source / file).write_bytes(content.encode())
    at = f"2027-03-{day:02}T18:00:00Z"
    extra = []
    if evidence:
        doc = dict(schema="export-receipt/1", job="export-" + name, scope="test", cut=at,
                   captured_at=at, expected_pages=1, received_pages=[1], basis="independent_export",
                   files={k: hashlib.sha256(v.encode()).hexdigest() for k, v in files.items()},
                   deal_ids=["Deal-Move", "Deal-Due", "Deal-Later", "Deal-NoOwner", "Deal-Other", "Deal-Win"])
        receipt = root / (name + ".json")
        receipt.write_text(json.dumps(doc), encoding="utf-8")
        extra = ["--receipt", receipt, "--scope", "test", "--job", doc["job"]]
    run("workspace", source, "--at", at, *extra, "--out", root / name, expected=0 if assigned else 3)
    return root / name


def main():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        before = build(root, 8)
        now = build(root, 15, False)
        legacy = build(root, 16, evidence=False)
        for role in ("cro", "finance", "revops"):
            path = root / (role + ".json")
            run("report", now, "--role", role, "--prior", before, "--out", path, expected=4)
            raw = path.read_text(encoding="utf-8")
            assert all(x not in raw for x in ("Deal-", "East", "West", "export-15"))
            blocks = {x["title"]: x["rows"] for x in json.loads(raw)["sections"]}
            rows = blocks["Open exposure by assignment"]
            assert ["Unassigned", 1, "EUR 110.01"] in rows
            assert ["Assigned", 1, "EUR 250.00"] in rows and ["Open", 2, "EUR 360.01"] in rows
            assert ["Assigned", 3, "USD 150.92"] in rows
            if role == "finance":
                assert ["won", 1, "EUR 11.00"] in blocks["Closed since prior cut"]
        options = ["--role", "seller", "--owner", "West", "--prior", before]
        seller = root / "west.json"
        run("report", now, *options, "--through", "2027-03-17", "--out", seller, expected=4)
        raw = seller.read_text(encoding="utf-8")
        assert raw.count("Deal-Move") == raw.count("Deal-Due") == 1
        assert "Do not initiate outreach" in raw and "Confirm owner handoff" in raw
        assert all(key not in raw for key in ("East", "Deal-Other", "Deal-NoOwner", "Deal-Later", "Deal-Win"))
        for bad in ("2027-03-14", "2027-02-31", "20270317"):
            run("report", now, *options, "--through", bad, "--out", root / "bad.json", expected=2)
        path = root / "legacy.json"
        run("report", legacy, *options, "--through", "2027-03-17", "--out", path, expected=4)
        assert "Handoff withheld" in path.read_text(encoding="utf-8")
    print("Handoff and coverage reports passed.")


if __name__ == "__main__":
    main()
