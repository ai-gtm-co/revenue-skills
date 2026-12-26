"""Replay three fictional closes and inspect complete owner exports, including hidden bytes."""
from argparse import ArgumentParser, Namespace
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "workflows"))
from close_desk import generate
from decision_desk import review
from decisions import UPDATE
from local_paths import local_path
from ops_io import Stop, csv_bytes, decode, private, read, write
from workspace import workspace


def example(base):
    fixture = ROOT / "examples/close-desk"
    private(base).mkdir(mode=0o700)
    for name in ("cuts.json", "edits.csv", "current.csv"):
        write(base / name, read(fixture / name))
    previous = None
    for day, cut in zip(("08", "15", "22"), decode(read(base / "cuts.json"))["cuts"], strict=True):
        folder = base / cut["workspace"]
        workspace(Namespace(folder=fixture / day, out=folder, at=f"2027-01-{day}T17:00:00-06:00",
                            prepare=None, plan=None))
        book = base / cut["decisions"]
        review(Namespace(command="decisions", scope="north-fiction", folder=folder, owner=None,
                         changes=base / cut["changes"], out=book, previous=previous, updates=None))
        previous = book
    return base / "cuts.json"


def run(code, *args):
    result = subprocess.run([sys.executable, "-I", "-B", "-S", *args], cwd=ROOT, capture_output=True, timeout=90)
    assert result.returncode == code, (result.stdout, result.stderr)
    return result.stdout


class Reader(HTMLParser):
    def __init__(self, data):
        super().__init__()
        self.text = []
        self.skip = False
        self.feed(data.decode())
        self.close()

    def handle_starttag(self, tag, attrs):
        assert tag not in {"script", "iframe", "img", "form", "object", "link", "base"}
        for key, value in attrs:
            assert not key.startswith("on") and key != "src"
            if key == "href":
                assert value.startswith("#group")
        if tag in ("head", "template"):
            self.skip = True

    def handle_endtag(self, tag):
        if tag in ("head", "template"):
            self.skip = False

    def handle_data(self, value):
        if not self.skip:
            self.text.append(value)


def check(base):
    index = example(base)
    team = base / "team.html"
    raw = run(3, "review_queue.py", "--handoff", index, "--slots", "1", "--html", team)
    report = json.loads(raw)
    assert report["holds"] == 3 and report["authority"] == "none" and report["external_actions"] == 0
    rows = {x["record"]: x for x in report["topics"]}
    first = report["topics"][0]
    assert first["record"] == "D-HARBOR" and first["age_days"] == 14 and first["slot"] == 1
    assert first["previous_owner"] == "S-BIRCH" and first["owner"] == "S-ALDER"
    assert first["source"] == {"file": "deals.csv", "row": 4} and first["deadline"] == "2027-01-25"
    assert "Transferred" in first["changes"] and all(x["slot"] is None for x in report["topics"][1:])
    assert "Reopened hold" in rows["D-PINE"]["changes"] and rows["D-PINE"]["age_days"] == 0
    assert "New hold" in rows["D-QUARTZ"]["changes"]
    assert rows["D-GLASS"]["state"] == "MISSING" and rows["D-GLASS"]["age_days"] is None
    assert rows["D-TIDE"]["state"] == "REVIEW" and "Hold ended" in rows["D-TIDE"]["changes"]
    assert "S-BIRCH → S-ALDER" in "".join(Reader(read(team)).text)
    for seller, visible, hidden in [("S-ALDER", {"D-HARBOR", "D-PINE"}, "S-BIRCH"),
                                    ("S-BIRCH", {"D-QUARTZ", "D-TIDE"}, "S-ALDER")]:
        desk, agenda = (base / (seller + suffix) for suffix in ("-desk.html", "-agenda.html"))
        options = ["--handoff", index, "--owner", seller]
        summary = run(3, "gtm.py", "dashboard", *options, "--out", desk)
        data = run(3, "review_queue.py", *options, "--html", agenda)
        filtered = json.loads(data)
        assert {r["record"] for r in filtered["topics"]} == visible
        assert json.loads(summary)["holds"] == filtered["holds"]
        forbidden = [hidden, "D-GLASS", "north-fiction", str(base), "previous_owner", "current.csv"]
        for key in rows.keys() - visible:
            forbidden.extend([key, rows[key]["proposal_id"], rows[key]["deadline"]])
        for blob in (summary, data, read(agenda), read(desk)):
            assert all(marker.encode() not in blob for marker in forbidden)
        for path in (desk, agenda):
            text = "".join(Reader(read(path)).text)
            assert all(k in text for k in visible)
            if seller == "S-ALDER":
                assert all(k in text for k in ("Oldest open hold", "14 full days", "S-ALDER", "Transferred",
                                               "2027-01-25", "deals.csv · row 4", "Reopened hold"))
        original = read(desk)
        run(2, "gtm.py", "dashboard", *options, "--out", desk)
        assert read(desk) == original

    def variant(name, cuts):
        path = base / (name + ".json")
        write(path, dict(schema="desk-cuts/1", cuts=cuts))
        return path

    def reject(path, owner=None):
        out = base / "invalid.html"
        try:
            generate(path, owner, out)
        except Stop:
            assert not out.exists()
            return
        raise AssertionError("Invalid close accepted")

    cuts = decode(read(index))["cuts"]
    single = generate(variant("one", cuts[:1]), None, None)
    assert single["prior"] is None and single["topics"][0]["age_days"] == 0
    assert first["proposal_id"] == next(r["proposal_id"] for r in single["topics"] if r["record"] == "D-HARBOR")
    later = variant("later", [*cuts[:-1], dict(cuts[-1], as_of="2027-01-23T23:00:00Z")])
    assert generate(later, None, None)["topics"][0]["age_days"] == 15
    reject(index, "s-alder")
    reject(variant("reverse", cuts[::-1]))
    reject(variant("duplicate", cuts[:1] * 2))
    reject(variant("early", [dict(cuts[-1], as_of="2027-01-22T17:00:00Z")]))
    reject(variant("wrong", [dict(cuts[0], decisions="book-15")]))
    reject(variant("unsafe", [dict(workspace="../work")]))
    write(base / "changed.csv", read(base / "edits.csv").replace(b"contracting", b"payment"))
    reject(variant("stale", [dict(cuts[0], changes="changed.csv"), *cuts[1:]]))
    # A missing observation cannot prove either resolution or uninterrupted age.
    gap = variant("gap", [{k: v for k, v in c.items() if k != "decisions" and (i != 1 or k != "changes")}
                          for i, c in enumerate(cuts)])
    returned = generate(gap, "S-ALDER", None)["topics"][0]
    assert "Returned" in returned["changes"] and returned["age_days"] == 0
    # The final decision is later than the close. Reuse stays blocked even once recorded.
    key = rows["D-TIDE"]["proposal_id"]
    revision = decode(read(base / "book-22/history.json"))["items"][key]["revision"]
    updates = base / "updates.csv"
    write(updates, csv_bytes(UPDATE, [
        [key, revision, status, "reviewer-fiction", f"2027-01-22T{hour}:00:00-06:00", "audit-fiction"]
        for hour, status in [(18, "ACCEPTED"), (19, "COMPLETED")]]))
    review(Namespace(command="decisions", scope="north-fiction", folder=base / "cut-22", owner=None,
                     changes=base / "current.csv", out=base / "final", previous=base / "book-22", updates=updates))
    final = dict(cuts[-1], decisions="final")
    reject(variant("future", [*cuts[:-1], final]))
    after = variant("after", [*cuts[:-1], dict(final, as_of="2027-01-22T19:00:00-06:00")])
    result = generate(after, "S-BIRCH", None)
    assert result["topics"][-1]["state"] == "COMPLETED" and result["holds"] == 1
    assert "reviewer-fiction" not in json.dumps(result) and "audit-fiction" not in json.dumps(result)

    # Keep custom paths, cross-owner links, free text and unsupported deadlines out of the projection.
    source = base / "exports"
    source.mkdir()
    write(source / "S-OTHER.csv", b"deal_id,owner,stage,deal_name\nD-<test>,S-ONE,open,S-OTHER\n")
    write(source / "activities.csv", b"activity_id,owner,deal_id,status,kind,due_at\n"
          b"A-OTHER,S-OTHER,D-<test>,open,call,2027-01-22T15:00:00Z\n")
    write(base / "edit.csv", b"deal_id,field,expected,proposed,reason\n"
          b"D-<test>,close_date,2027-02-01,2027-02-22,https://example.invalid/S-OTHER\n")
    workspace(Namespace(folder=source, out=base / "custom", at="2027-01-22T17:00:00Z", prepare=None, plan=None))
    custom = variant("custom-cuts", [dict(workspace="custom", changes="edit.csv")])
    page = base / "custom.html"
    scoped = generate(custom, "S-ONE", page, 0)
    assert scoped["holds"] == 1 and scoped["topics"][0]["deadline"] is None
    assert scoped["topics"][0]["slot"] is None and b"Unavailable" in read(page)
    assert b"D-&lt;test&gt;" in read(page)
    for marker in (b"S-OTHER", b"A-OTHER", b"example.invalid", b"D-<test>"):
        assert marker not in read(page)
    assert "S-OTHER" not in json.dumps(scoped)
    # A quarantined lead can still restrict a linked contact. Keep its row out of a seller file.
    links = base / "linked"
    links.mkdir()
    write(links / "contacts.csv", b"Id,AccountId\nC1,A1\nC2,A2\n")
    write(links / "deals.csv", b"Deal ID,Contact ID,Stage,OwnerId\nD1,C1,open,S-ONE\nD2,C2,open,S-ONE\n")
    write(links / "leads.csv", b"Lead ID,Contact ID,OwnerId,Status,Due at,Do not contact\n"
          b"L1,C1,S-OTHER,unknown,2027-01-15,true\nL2,C2,S-ONE,new,2027-01-15,true\n")
    workspace(Namespace(folder=links, out=base / "restricted", at="2027-01-22T17:00:00Z", prepare=None, plan=None))
    restricted = generate(variant("restrictions", [dict(workspace="restricted")]), "S-ONE", None)
    assert restricted["coverage_warning"] and restricted["state"] == "HOLD"
    assert {r["record"]: r["source"] for r in restricted["topics"]} == {
        "C1": {"file": "contacts.csv", "row": 2}, "C2": {"file": "leads.csv", "row": 3}}
    for path in [base / "book-08/history.json", base / "cut-15/context.json"]:
        original = read(path)
        path.write_bytes(original + b" ")
        reject(index)
        path.write_bytes(original)
    assert json.loads(run(4, "review_queue.py", "--example")) == decode(read(ROOT / "docs/example-agenda.json"))
    assert json.loads(run(3, "gtm.py", "dashboard", "--demo", "--out", base / "demo.html"))["proposals"] == 13


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--example", type=local_path, help="Prepare only the fictional inputs in a new private folder.")
    args = cli.parse_args()
    if args.example:
        example(args.example)
        print("Prepared three fictional closes and their decision books. Open the desk guide for the next step.")
    else:
        with TemporaryDirectory() as tmp:
            check(Path(tmp) / "closes")
        print("Passed close replay, hold age, owner isolation, evidence checks and existing desk and agenda examples.")
