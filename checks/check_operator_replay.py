"""Compare public CLI output with independent totals on shuffled fictional exports."""
from collections import Counter
import csv
from datetime import date, timedelta
import json
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
CUT = date(2027, 2, 25)


def invoke(expected, *tail):
    p = subprocess.run([sys.executable, "-I", "-B", "-S", "ops.py", *tail], cwd=ROOT,
                       stdin=subprocess.DEVNULL, capture_output=True, timeout=45)
    assert not p.stderr and p.returncode == expected, (p.returncode, p.stderr)
    result = json.loads(p.stdout)
    assert result["authority"] == "none" and b"Owner-" not in p.stdout and b"Opportunity-" not in p.stdout
    assert result["population"] == "UNVERIFIED"
    return result


def save(path, records, fields):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)


def replay(folder, seed):
    rng = Random(seed)
    rows = [dict(Id=f"Opportunity-{n:04}", OwnerId=f"Owner-{n % 4}", StageName="Proposal",
                 AmountMinor=rng.randrange(100_000_000), CurrencyIsoCode=rng.choice(["EUR", "USD", "JPY"]),
                 CloseDate=(CUT + timedelta(days=rng.randrange(-15, 20))).isoformat(),
                 DoNotContact="yes" if n % 3 == 0 else "no")
            for n in range(180)]
    before = folder / "before.csv"
    current = folder / "current.csv"
    raw = folder / "unpriced.csv"
    keys = list(rows[0])
    save(before, rows[:160], keys)
    opening, ending = Counter(), Counter()
    for row in rows[:160]:
        opening[row["CurrencyIsoCode"]] += row["AmountMinor"]
    for n, row in enumerate(rows):
        if n % 7 == 0:
            row["StageName"] = "Closed Won"
        elif n % 5 == 0:
            row["AmountMinor"] //= 2
        if n % 17 and row["StageName"] == "Proposal":
            ending[row["CurrencyIsoCode"]] += row["AmountMinor"]
    rows = [r for n, r in enumerate(rows) if n % 17]
    overdue = {r["Id"] for r in rows if r["StageName"] == "Proposal" and date.fromisoformat(r["CloseDate"]) < CUT}
    rng.shuffle(rows)
    rng.shuffle(keys)
    save(current, rows, keys)
    save(raw, rows, [k for k in keys if k != "CurrencyIsoCode"])
    week = invoke(4, "week", before, current, "--from-date", "2027-02-18", "--as-of", str(CUT))
    assert week["counts"]["absent"] == 10
    for unit, start in opening.items():
        bridge = week["bridge_minor"][unit]
        assert bridge["opening"] == start and bridge["ending"] == ending[unit]
        assert sum(value for name, value in bridge.items() if name != "ending") == ending[unit]
    out = folder / f"call-{seed}.json"
    call = invoke(3, "pipeline", raw, "--as-of", str(CUT), "--out", out)
    assert call["coverage"]["financial"]["eligible"] == 0 and not call["open_minor"]
    records = json.loads(out.read_bytes())["records"]
    assert {r["id"] for r in records if "past_close" in r["issues"]} == overdue
    assert len(records) == len(rows)
    owner = folder / f"owner-{seed}.json"
    invoke(3, "pipeline", raw, "--as-of", str(CUT), "--out", owner, "--owner", "Owner-2")
    questions = json.loads(owner.read_bytes())["records"]
    lookup = {r["Id"]: r for r in rows}
    assert all(lookup[q["id"]]["OwnerId"] == "Owner-2" for q in questions)
    assert all(q["contact_restriction"] == "restricted" for q in questions
               if lookup[q["id"]]["DoNotContact"] == "yes")
    assert {q["id"] for q in questions if "past_close" in q["issues"]} == {
        k for k in overdue if lookup[k]["OwnerId"] == "Owner-2"}
    assert invoke(3, "task", "--read", out)["summary"]["rows"] == len(rows)


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        for seed in (78, 91, 802):
            replay(Path(tmp), seed)
    print("Shuffled snapshots, unpriced dates, isolated questions and aggregate agent views passed.")
