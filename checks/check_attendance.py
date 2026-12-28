"""Replay fictional attendance cases through the offline CLI from outside the checkout."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
CMD = [sys.executable, "-I", "-B", "-S", ROOT / "attendance.py"]
DEMO = json.loads((ROOT / "examples/attendance.json").read_text(encoding="utf-8"))
CSV_DIR = ROOT / "examples/attendance-csv"


def check(folder):
    path = Path(folder) / "fictional ledger.json"

    def run(data=None, code=0, include_trace=False):
        args = ["--demo"]
        if data is not None:
            raw = data if isinstance(data, bytes) else json.dumps(data).encode()
            path.write_bytes(raw)
            args = ["--input", path]
        if include_trace:
            args.append("--private")
        proc = subprocess.run([*CMD, *args, "--json"], cwd=folder, capture_output=True, timeout=10)
        assert proc.returncode == code and not proc.stderr, (proc.stdout, proc.stderr)
        result = json.loads(proc.stdout)
        assert result["authority"] == "none" and result["external_actions"] == 0
        assert result["state"] == {0: "REVIEW", 2: "INVALID", 3: "HOLD"}[code]
        assert result["mode"] == ("synthetic" if data is None else "local")
        if code == 2:
            assert result["error"] and not {"trace", "periods", "total"} & result.keys()
        if not include_trace:
            assert "trace" not in result and all(k not in proc.stdout for k in
                                                (b"Mint", b"Seat21", b"KiteLab", b"Roster8", b"Scan67"))
        if data is not None:
            assert path.read_bytes() == raw
        return result

    report = run()
    assert report["timezone"] == "UTC" and report["currency"] == "USD"
    march, april = report["periods"]
    assert march["month"] == "2026-03" and april["month"] == "2026-04"
    assert march["valid_registrations"] == 2 and march["cancelled"] == 1
    assert march["spend_minor"] == march["cost_per_attendee_minor"] == 18750
    assert april["events"] == april["unique_attendees"] == 0 and april["spend_minor"] == 4250
    assert april["cost_per_attendee_minor"] is april["cost_per_registrant_minor"] is None
    total = report["total"]
    assert total["registrations"] == 3 and total["checkins"] == 1
    assert total["unique_registrants"] == total["unique_attendees"] == 1
    assert total["spend_minor"] == total["cost_per_attendee_minor"] == total["cost_per_registrant_minor"] == 23000
    local = run(DEMO, include_trace=True)
    assert local["total"] == total
    assert [(r["id"], r["decision"]) for r in local["trace"]] == [
        ("Seat21", "NO_CHECKIN"), ("Seat29", "ATTENDED"), ("Seat54", "CANCELLED")]
    assert local["trace"][1]["checkin"]["id"] == "Scan67"
    assert local["trace"][1]["identity_ref"] == "Roster8"
    shuffled = deepcopy(DEMO)
    for table in ("periods", "registrations"):
        shuffled[table].reverse()
    assert run(shuffled, include_trace=True) == local

    missing = run(dict(DEMO, checkins=[]))["total"]
    assert missing["unique_attendees"] == 0 and missing["cost_per_attendee_minor"] is None
    assert missing["unique_registrants"] == 1 and missing["cost_per_registrant_minor"] == 23000
    empty = run(dict(DEMO, events=[], registrations=[], checkins=[]))["total"]
    assert empty["spend_minor"] == 23000 and empty["cost_per_attendee_minor"] is None

    # A second valid scan for the same person can raise only the registration count.
    more = deepcopy(DEMO)
    more["checkins"].append(dict(id="Scan81", registration="Seat21", at="2026-03-18T16:00:00Z"))
    both = run(more)["total"]
    assert both["attended_registrations"] == 2 and both["unique_attendees"] == 1
    more["events"].append(dict(id="Forge", start="2026-04-01T00:00:00Z", end="2026-04-01T01:00:00Z"))
    more["registrations"].append(dict(more["registrations"][0], id="Seat88", event="Forge"))
    more["checkins"].append(dict(id="Scan82", registration="Seat88", at="2026-04-01T00:00:00Z"))
    repeat = run(more)
    assert [p["unique_attendees"] for p in repeat["periods"]] == [1, 1]
    assert repeat["total"]["unique_attendees"] == repeat["total"]["unique_registrants"] == 1
    assert repeat["total"]["cost_per_attendee_minor"] == 23000
    more["events"][1]["start"] = "2026-03-31T23:59:59Z"
    assert [p["events"] for p in run(more)["periods"]] == [2, 0]

    conflict = deepcopy(DEMO)
    conflict["checkins"].append(dict(id="Scan99", registration="Seat54", at="2026-03-18T16:08:00Z"))
    held = run(conflict, 3)["total"]
    assert held["cancellation_conflicts"] == 1 and held["unique_attendees"] == 1
    assert held["cost_per_attendee_minor"] is held["cost_per_registrant_minor"] is None
    conflict["registrations"][2]["cancelled_at"] = "2026-03-18T16:00:01Z"
    conflict["periods"][0]["spend_minor"] = 1
    late = run(conflict)
    assert late["total"]["late_cancellations"] == 1 and late["total"]["unique_attendees"] == 2
    assert late["periods"][0]["cost_per_attendee_minor"] == 1   # half a cent rounds up
    assert late["total"]["cost_per_attendee_minor"] == 2126
    conflict["periods"][0]["spend_minor"] = 0
    assert run(conflict)["periods"][0]["cost_per_attendee_minor"] == 0

    unknown = deepcopy(DEMO)
    unknown["registrations"][1].update(person=None, identity_ref=None)
    held = run(unknown, 3)
    assert held["total"]["identity_pending"] == 1 and held["total"]["unique_attendees"] == 0
    assert held["periods"][0]["state"] == "HOLD" and held["periods"][1]["state"] == "REVIEW"
    assert held["total"]["cost_per_attendee_minor"] is None

    for table in ("periods", "events", "registrations", "checkins"):
        dup = deepcopy(DEMO)
        dup[table].append(dup[table][0])
        assert "repeats" in run(dup, 2)["error"]
    for table, index, changes in [
        ("periods", 1, dict(id="2026-05")), ("periods", 1, dict(id="2026-13")),
        ("periods", 0, dict(spend_minor=True)), ("periods", 0, dict(spend_minor=-1)),
        ("periods", 0, dict(spend_minor=2.5)), ("periods", 0, dict(spend_minor=10**12 + 1)),
        ("registrations", 1, dict(id="Seat21")), ("registrations", 1, dict(person="Other")),
        ("registrations", 0, dict(identity_ref=None)), ("registrations", 1, dict(event="Missing")),
        ("registrations", 2, dict(cancelled_at="2026-02-30T11:30:00Z")),
        ("events", 0, dict(start="2026-02-28T16:00:00Z")), ("events", 0, dict(start="2026-03-18T16:00:00")),
        ("events", 0, dict(end="2026-03-18T16:00:00Z")), ("checkins", 0, dict(registration="Unknown")),
        ("checkins", 0, dict(at="2026-03-18T17:00:00Z")), ("checkins", 0, dict(at="2026-03-18T15:59:59Z")),
        ("checkins", 0, dict(extra=True)),
    ]:
        bad = deepcopy(DEMO)
        bad[table][index].update(changes)
        run(bad, 2)
    run(dict(DEMO, checkins=[*DEMO["checkins"], dict(DEMO["checkins"][0], id="Scan85")]), 2)
    run(dict(DEMO, currency="EUR"), 2)
    run(dict(DEMO, periods=[]), 2)
    run(b'{"currency":"USD","currency":"USD"}', 2)
    run(b"\xff", 2)


def check_csv(folder):
    source = Path(folder) / "fictional exports"
    source.mkdir()
    files = {p.name: p.read_text(encoding="utf-8") for p in CSV_DIR.glob("*.csv")}
    ledger, sessions, bookings, contacts, entry = (
        "Spend.csv", "Events.csv", "Bookings.csv", "Reviewed contacts.csv", "Entry.csv")
    assert set(files) == {ledger, sessions, bookings, contacts, entry}

    def run(code=0, *, changes=None, include_trace=False, single=False, exceptions=False):
        expected = {}
        for name, value in (files | (changes or {})).items():
            path = source / name
            if value is None:
                path.unlink(missing_ok=True)
                continue
            expected[name] = value if isinstance(value, bytes) else value.encode("utf-8-sig")
            path.write_bytes(expected[name])
        args = ["--input", source / ledger] if single else ["--csv-dir", source]
        if exceptions:
            args.append("--exceptions")
        if include_trace:
            args.append("--private")
        proc = subprocess.run([*CMD, *args, "--json"], cwd=folder, capture_output=True, timeout=10)
        assert proc.returncode == code and not proc.stderr, (proc.stdout, proc.stderr)
        assert {p.name: p.read_bytes() for p in source.iterdir()} == expected
        result = json.loads(proc.stdout)
        assert result["mode"] == "local" and result["authority"] == "none" and result["external_actions"] == 0
        assert result["state"] == {0: "REVIEW", 2: "INVALID", 3: "HOLD"}[code]
        assert all(token not in proc.stdout for token in
                   (b"fictional exports", b"LinkA", b"stage hire", b"Moon Workshop", b"SecretValue"))
        if code == 2:
            assert result["error"] and not {"trace", "periods", "total", "exceptions"} & result.keys()
        if not include_trace or code == 2:
            assert "trace" not in result
            assert all(token not in proc.stdout for token in (b"Pass1", b"Comet", b"Map51", b"Orbit7", b"Gate1"))
        return result

    report = run()
    reordered = "Booking,Entry ID,First Scan UTC\n" + "".join(
        f"Pass{i},Gate{i},2027-01-15T09:0{i-1}:00Z\n" for i in range(1, 4))
    assert run(changes={entry: reordered.encode()}) == report
    jan, feb, mar = report["periods"]
    assert [p["spend_minor"] for p in (jan, feb, mar)] == [124000, 0, 1001]
    assert feb["events"] == mar["events"] == 0
    assert feb["cost_per_attendee_minor"] is mar["cost_per_attendee_minor"] is None
    total = report["total"]
    assert total["spend_minor"] == 125001 and total["cost_per_attendee_minor"] == 62501
    assert total["valid_registrations"] == total["checkins"] == 3 and total["cancelled"] == 1
    assert total["unique_attendees"] == total["unique_registrants"] == 2
    detailed = run(include_trace=True)
    assert "--private" in run(2, exceptions=True)["error"]
    assert run(include_trace=True, exceptions=True) == dict(report, exceptions=[])
    # A missing mapping affects two bookings. Reverse input order so that
    # source row numbers differ from the sorted output positions.
    header, *items = files[bookings].splitlines()
    revised = "\n".join([header, *reversed(items)]).replace("LinkA", "Unknown").replace("LinkB", "Unknown")
    issues = {bookings: revised, entry: files[entry].replace("Pass1", "Pass4")}
    aggregate = run(3, changes=issues)
    subset = run(3, changes=issues, include_trace=True, exceptions=True)
    flagged = subset.pop("exceptions")
    assert subset == aggregate and aggregate["total"]["registrations"] == 4
    assert [(r["id"], r["decision"], r["registration_row"], r["checkin_row"]) for r in flagged] == [
        ("Pass1", "IDENTITY_PENDING", 4, None), ("Pass2", "IDENTITY_PENDING", 3, 2),
        ("Pass4", "CANCELLATION_CONFLICT", 1, 1)]
    assert "Pass3" not in str(flagged) and "Roster" not in str(flagged)
    assert detailed["total"] == total
    assert [r["decision"] for r in detailed["trace"]] == ["ATTENDED"] * 3 + ["CANCELLED"]
    assert detailed["trace"][0]["identity_ref"] == "Map51"
    assert detailed["trace"][0]["checkin"]["id"] == "Gate1"
    empty = run(changes={k: v.splitlines()[0] for k, v in files.items() if k != ledger})
    assert empty["total"]["events"] == 0 and empty["total"]["spend_minor"] == 125001
    for changes in ({bookings: files[bookings].replace("LinkA", "")},
                    {bookings: files[bookings].replace("LinkA", "Missing")},
                    {contacts: files[contacts].replace("LinkA,Comet,Map51", "LinkA,,")}):
        held = run(3, changes=changes)
        assert held["total"]["identity_pending"] == 1
        assert held["total"]["cost_per_attendee_minor"] is held["total"]["cost_per_registrant_minor"] is None
    conflict = run(3, changes={entry: files[entry].replace("Pass1", "Pass4")})
    assert conflict["total"]["cancellation_conflicts"] == 1

    assert "--csv-dir" in run(2, single=True)["error"]
    for name, content in files.items():
        assert name in run(2, changes={name: None})["error"]
        repeated = content.rstrip() + "\n" + content.splitlines()[1]
        assert name in run(2, changes={name: repeated})["error"]
    for name, old, new in [
        (ledger, "Net USD", "GL code"), (ledger, "GL code", "SecretValue"),
        (ledger, "2027-01", "2027-13"), (ledger, "6100", ""),
        (ledger, "1,200.11", "12,00.11"), (ledger, "1,200.11", "1.234"),
        (ledger, "1,200.11", "1e2"), (ledger, "1,200.11", "SecretValue"),
        (ledger, "10.01", "-0.01"), (ledger, "10.01", "10000000000.01"),
        (sessions, "09:00:00Z", "10:00:00Z"), (sessions, "09:00:00Z", "09:00"),
        (bookings, "Orbit7", "SecretValue"), (bookings, "LinkA", "bad id"),
        (bookings, "LinkA,", "LinkA,SecretValue"), (contacts, "Map51", ""),
        (contacts, "Map52", "Map51"), (entry, "Pass1", "SecretValue"),
        (entry, "Pass1", "Pass2"), (entry, "09:00:00Z", "10:00:00Z"),
    ]:
        assert old in files[name]
        assert name in run(2, changes={name: files[name].replace(old, new, 1)}, include_trace=True)["error"]
    for bad in (b"\xff", b"x" * (4 * 1024 * 1024 + 1), files[entry].rstrip() + '\n"unfinished',
                files[entry].replace("Pass1", "Pass1,extra"), files[entry].replace("Gate1,", ""),
                files[entry].splitlines()[0] + "\n" + "Gate1,Pass1,2027-01-15T09:00:00Z\n" * 5001):
        assert entry in run(2, changes={entry: bad})["error"]
    gap = files[ledger].replace("2027-02", "2027-04")
    assert "every month" in run(2, changes={ledger: gap})["error"]
    for name, alternate in [(ledger, "Ledger.csv"), (sessions, "Sessions.csv")]:
        assert run(changes={name: None, alternate: files[name]}) == report
        assert "only one" in run(2, changes={alternate: files[name]})["error"]
        (source / alternate).unlink()


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        check(work)
        check_csv(work)
    print("Attendance checks passed.")
