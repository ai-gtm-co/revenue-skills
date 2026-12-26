"""Offline queue-clock boundaries. Add --connected when Lead Routing is installed alongside."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "workflows"))
import staffed
import operating

sample = ROOT / "skills/gtm-lead-response/references/clock.json"
doc = json.loads(sample.read_bytes())
lead = doc["leads"][0]
result = staffed.evaluate(doc)
assert result["state"] == "REVIEW"
row = result["rows"][0]
assert row["staffed_seconds"] == 1500 and row["due_at"] == "2026-11-10T14:20:00Z"
assert row["unanswered"] and row["elapsed_seconds"] == 318300
tables = {"leads": [dict(lead, source="sample")], "deals": []}
issues = []
operating.apply(tables, issues, staffed.instant(doc["as_of"]), {"queues": doc["queues"]})
assert not issues and tables["leads"][0]["due_at"] == "2026-11-10T14:20:00+00:00"


def review(queue, start, cut, human=None):
    replies = [dict(kind="human", at=human)] if human else []
    return staffed.evaluate(dict(doc, as_of=cut, queues={"East": queue},
                                 leads=[dict(id="L", owner="S", queue="East", arrived_at=start, replies=replies)]))


for date, offset, seconds in [("2026-03-08", "-05:00", 7200), ("2026-11-01", "-04:00", 14400)]:
    spec = dict(zone="America/New_York", week=[[7, "00:00", "04:00"]], holidays=[], target_minutes=120)
    cut = date + "T03:00:00" + ("-04:00" if offset == "-05:00" else "-05:00")
    start = date + "T00:00:00" + offset
    row = review(spec, start, cut, cut)["rows"][0]
    assert row["staffed_seconds"] == seconds, row
    assert row["issues"] == ([] if seconds == 7200 else ["REPLIED_LATE"])
    bad = dict(spec, week=[[7, "02:30" if seconds == 7200 else "01:30", "05:00"]])
    assert review(bad, start, cut)["state"] == "UNVERIFIED"

start, cut = "2026-11-06T23:50:00Z", "2026-11-07T00:20:00Z"
night = dict(zone="UTC", week=[[5, "22:00", "02:00"]], holidays=[], target_minutes=30)
assert review(night, start, cut)["rows"][0]["issues"] == ["DUE_NOW"]
holiday = dict(night, holidays=["2026-11-07"])
assert review(holiday, start, cut)["rows"][0]["staffed_seconds"] == 600
limited = dict(target_minutes=31, windows=[[start, cut]])
assert review(limited, start, cut)["rows"][0]["issues"] == ["COVERAGE_GAP"]
assert review(dict(limited, windows=[[start, cut]] * 2), start, cut)["state"] == "UNVERIFIED"
assert staffed.evaluate(dict(doc, leads=[lead, lead]))["unverified"] == 2
assert staffed.evaluate(dict(doc, leads=[dict(lead, queue="Missing")]))["state"] == "UNVERIFIED"
if "--connected" in sys.argv:
    with tempfile.TemporaryDirectory() as tmp:
        proof = Path(tmp) / "proof.json"
        subprocess.run([sys.executable, "-I", "-B", "-S", ROOT.parent / "lead-routing/arrival_evidence.py",
                        "--example", "--origin", "2026-11-06T21:49:56Z", "--save", proof],
                       check=True, capture_output=True)
        route = json.loads(proof.read_bytes())
        result = staffed.evaluate(doc, route)
        assert result["state"] == "HOLD" and result["rows"][0]["issues"] == ["CHECK_FALLBACK"]
        other = dict(doc, leads=[dict(lead, arrived_at="2026-11-06T16:50:00.001-05:00")])
        assert staffed.evaluate(other, route)["state"] == "UNVERIFIED"
print("Passed holidays, transfers, overnight shifts, both DST boundaries and partial coverage.")
