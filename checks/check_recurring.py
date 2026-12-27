"""Exercise recurring reviews through the offline CLI using only fictional data."""
from hashlib import sha256
import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "examples/recurring"
DEALS = ROOT / "examples/call-review/opportunities.csv"
LEADS = ROOT / "examples/standup/leads.csv"
NEXT = LEADS.with_name("next.csv")


def cli(code, *args):
    process = subprocess.run([sys.executable, "-I", "-B", "-S", "ops.py", *map(str, args)],
                             cwd=ROOT, capture_output=True)
    assert process.returncode == code and not process.stderr, (args, process.stdout, process.stderr)
    result = json.loads(process.stdout)
    assert result["authority"] == "none"
    assert result["state"] == {0: "REVIEW", 2: "INVALID", 3: "HOLD"}[code]
    for value in (b"Desk-", b"F-10", b"@opal", b"0074", b"Lead Owner", b"fictional-", b"sha256", b"PRIVATE"):
        assert value not in process.stdout, (value, result)
    if args[0] == "recurring" and code != 2:
        assert result["exploratory"] and result["population"] == "UNVERIFIED"
    return result


def load(path):
    return json.loads(path.read_bytes())


def snapshot(book):
    return {p.relative_to(book): (p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None)
            for p in book.rglob("*")}


def cut(file, book, config, day, *extra, code=3, exported=None):
    return cli(code, "recurring", file, "--config", config, "--book", book,
               "--as-of", day, "--exported-on", exported or day, *extra)


def owner(book, label, path, code=3):
    return cli(code, "recurring", "--verify", "--book", book, "--owner", label, "--out", path)


def pipeline(folder):
    book, config, plan = folder / "pipeline", FIX / "pipeline.json", folder / "map.json"
    cli(0, "inspect", DEALS, "--target", "pipeline-review", "--plan", plan)
    first = cut(DEALS, book, config, "2027-01-15", "--plan", plan)
    assert first["changes"]["new"] == 10 and first["unmatched_rows"] == 2
    args = FIX / "jan16.csv", book, config, "2027-01-16", "--plan", plan
    second = cut(*args)
    assert second["transfers"] == second["retained_blocks"] == 1
    assert second["changes"] == dict(new=1, persistent=7, resolved=2, reopened=0, deferred=1)
    revision = book / "000002"
    review = load(revision / "review.json")
    assert review["parent"] == sha256((book / "000001/review.json").read_bytes()).hexdigest()
    assert review["transfers"] == [dict(id="F-101", previous="Desk-East", current="Desk-West")]
    assert review["changes"]["deferred"] == [["F-104", "contact_restricted"]]
    assert review["input_sha256"] == sha256(args[0].read_bytes()).hexdigest()
    for key, file in (("report", revision / "report.json"), ("config", config), ("plan", plan)):
        assert review[key + "_sha256"] == sha256(file.read_bytes()).hexdigest()
    plain = folder / "plain.json"
    cli(3, "pipeline", args[0], "--as-of", args[3], "--plan", plan, "--out", plain)
    assert plain.read_bytes() == (revision / "report.json").read_bytes()
    saved = snapshot(book)
    assert cut(*args) == cli(3, "recurring", "--verify", "--book", book) == second
    cut(DEALS, book, config, args[3], "--plan", plan, code=2)
    cut(*args[:4], code=2)
    changed = folder / "other-map.json"
    changed.write_bytes(plan.read_bytes() + b" ")
    cut(*args[:4], "--plan", changed, code=2)
    assert snapshot(book) == saved
    east = folder / "east.json"
    owner(book, "Desk-East", east)
    assert load(east)["records"] == [dict(id="F-104", issues=["past_close"], contact_restriction="restricted")]
    for value in ("F-101", "Desk-West", "F-105", "EUR", "previous", "sha256", "transfer"):
        assert value not in east.read_text()
    owner(book, "Desk-East", east, 2)
    owner(book, "desk-east", folder / "invalid.json", 2)
    owner(book, "Desk-West", book / "INVALID.json", 2)
    assert not (folder / "invalid.json").exists() and snapshot(book) == saved
    third = cut(FIX / "jan17.csv", book, config, "2027-01-17", "--plan", plan)
    assert third["changes"]["reopened"] == 1
    assert load(book / "000003/review.json")["changes"]["reopened"] == [["F-101", "past_close"]]
    for name in ("report.json", "config.json", "plan.json", "review.json", "digest.txt"):
        path = book / "000001" / name
        original = path.read_bytes()
        path.write_bytes(original + b" ")
        cli(2, "recurring", "--verify", "--book", book)
        cut(FIX / "jan17.csv", book, config, "2027-01-17", "--plan", plan, code=2)
        path.write_bytes(original)
    assert cli(3, "recurring", "--verify", "--book", book) == third


def unavailable(folder):
    book, config, raw = folder / "dates", FIX / "pipeline.json", folder / "deals.csv"
    cut(DEALS, book, config, "2027-01-15")
    raw.write_bytes(DEALS.read_bytes().replace(b"2027-01-06", b"").replace(b"2027-01-04", b""))
    cut(raw, book, config, "2027-01-16")
    changes = load(book / "000002/review.json")["changes"]
    assert changes["deferred"] == [["F-101", "past_close"], ["F-101", "stale_next_step"]]
    assert changes["resolved"] == []
    # Replay the same sequence in an independent destination. Paths and wall time must have no effect.
    other = folder / "repeat"
    cut(DEALS, other, config, "2027-01-15")
    cut(raw, other, config, "2027-01-16")
    for path in book.rglob("*"):
        if path.is_file():
            assert path.read_bytes() == (other / path.relative_to(book)).read_bytes()
    no_flags = folder / "no-flags.json"
    spec = load(config)
    spec["headers"].pop()
    no_flags.write_text(json.dumps(spec))
    raw.write_text(",".join(spec["headers"]) + "\nF-101,Desk-A,Open,1.00,USD,2027-01-23,Check,2027-01-22")
    assert cut(raw, folder / "unknown", no_flags, "2027-01-15")["unknown_restrictions"] == 1


def inbound(folder):
    book, config = folder / "inbound", FIX / "inbound.json"
    first = cut(LEADS, book, config, "2026-04-09")
    assert first["unmatched_rows"] == 3 and first["changes"]["new"] == 8
    second = cut(NEXT, book, config, "2026-04-10")
    assert second["changes"] == dict(new=1, persistent=6, resolved=2, reopened=0, deferred=0)
    assert second["transfers"] == 0
    review = load(book / "000002/review.json")
    assert review["changes"]["new"] == [["0082", "contact_restricted"]]
    assert load(book / "000002/report.json")["input_sha256"] == sha256(NEXT.read_bytes()).hexdigest()
    scoped = folder / "one.json"
    owner(book, "Desk-A", scoped)
    for value in ("Desk-B", "0074", "0072", "@", "contact:", "sha256", "Request", "evidence"):
        assert value not in scoped.read_text()
    saved = snapshot(book)
    day = "2026-04-11"
    fresh = folder / "raw.csv"
    fresh.write_bytes(NEXT.read_bytes().replace(b"Estimate", b"PRIVATE"))
    cut(fresh, ROOT / "unsafe-book", config, day, code=2)
    cut(fresh, book, config, day, "--plan", folder / "map.json", code=2)
    for when in ("2026-04-08", "2026-04-10", "2026-05-01", "20260411", "2026-04-31"):
        cut(fresh, book, config, when, code=2)
    for stamp in ("2026-04-10", "2026-04-12"):
        cut(fresh, book, config, day, exported=stamp, code=2)
    cut(LEADS, book, config, day, code=2)
    bad = folder / "drift.csv"
    lines = LEADS.read_bytes().splitlines()
    for raw in (b"\r\n".join([lines[0], *reversed(lines[1:])]), NEXT.read_bytes().replace(b"Lead Owner", b"PRIVATE"),
                NEXT.read_bytes().replace(b"Lead ID,Lead Owner", b"Lead Owner,Lead ID"),
                NEXT.read_bytes().replace(b",", b"|"), lines[0] + b"\n", b"bad,width\n1"):
        bad.write_bytes(raw)
        cut(bad, book, config, day, code=2)
    replacement = folder / "revision.json"
    updated = dict(load(config), version=2, valid_from=day)
    for delta in ({"version": 1}, {"version": True}, {"scope": "PRIVATE"}, {"workflow": "pipeline"},
                  {"valid_from": "2026-04-10"}, {"schema": "unknown"}, {"extra": True}):
        replacement.write_text(json.dumps({**updated, **delta}))
        cut(fresh, book, replacement, day, code=2)
    assert snapshot(book) == saved
    replacement.write_text(json.dumps(updated))
    assert cut(fresh, book, replacement, day)["revision"] == "000003"
    assert load(book / "000003/review.json")["version"] == 2
    reordered = folder / "reordered.csv"
    with fresh.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    def reverse_columns():
        with reordered.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(row[::-1] for row in rows)
    reverse_columns()
    day = "2026-04-12"
    cut(reordered, book, replacement, day, "--confirm-reorder", code=2)
    rows[1][rows[0].index("Request")] = "New service"
    reverse_columns()
    cut(reordered, book, replacement, day, code=2)
    assert cut(reordered, book, replacement, day, "--confirm-reorder")["revision"] == "000004"
    rows[0][0] = "Unexpected"
    reverse_columns()
    cut(reordered, book, replacement, "2026-04-13", "--confirm-reorder", code=2)


def identity(folder):
    book, config, raw = folder / "identity", FIX / "inbound.json", folder / "cases.csv"
    header = LEADS.read_bytes().splitlines()[0].decode()
    def run(day, *rows):
        raw.write_text("\n".join([header, *rows]), encoding="utf-8")
        return cut(raw, book, config, f"2026-04-{day}")

    a = "01,Desk-A,2026-04-09T13:00Z,,a@example.test,PRIVATE,OK,no"
    b = "02,Desk-B,2026-04-09T13:00Z,VT,b@example.test,PRIVATE,OK,no"
    run(10, a, b)
    missing = run(11, b, a[2:])
    assert missing["changes"]["deferred"] == missing["absent_ids"] == missing["unmatched_rows"] == 1
    duplicate = run(12, b, a, a.replace("Desk-A", "Desk-B").replace(",no", ",yes"))
    assert duplicate["transfers"] == duplicate["changes"]["resolved"] == 0
    assert duplicate["unmatched_rows"] == 2 and duplicate["changes"]["deferred"] == 1
    returned = run(13, b, a.replace("Desk-A", "Desk-B"))
    assert returned["changes"]["persistent"] == returned["retained_blocks"] == 1
    assert returned["transfers"] == 0
    latest = run(14, b, a.replace("Desk-A", "Desk-B").replace("Z,,", "Z,VT,"))
    assert latest["changes"]["resolved"] == latest["retained_blocks"] == 1
    view = folder / "blocked.json"
    owner(book, "Desk-B", view)
    assert {r["id"]: r["contact_restriction"] for r in load(view)["records"]}["01"] == "restricted"
    raw.write_text(header + "\n" + b)
    assert cut(raw, folder / "clean", config, "2026-04-10", code=0)["active"] == 0


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        root = Path(directory)
        pipeline(root)
        unavailable(root)
        inbound(root)
        identity(root)
    print("Recurring pipeline and inbound checks passed.")
