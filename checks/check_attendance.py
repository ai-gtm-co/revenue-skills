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


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        check(work)
    print("Attendance checks passed.")
