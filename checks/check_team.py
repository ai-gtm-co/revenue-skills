"""Small offline replay for the review and reporting boundaries."""
from argparse import Namespace
from datetime import datetime
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "workflows"))

from audience import bridge
from decisions import UPDATE, attach, save
from operating import deadline, policy
from ops_io import Stop, csv_bytes, parse, write
from ops_map import transform
from seller import brief
from proposals import agenda, propose
from suite import read_run, run
from workspace import load, packet_matches, workspace


def import_boundaries():
    for data in (b'id,amount\nD1,"incomplete', b'{"records":[{"id":"D1"}],"totalSize":2}',
                 b'{"data":[{"id":"D1"}],"has_more":true}'):
        try:
            parse(data)
        except Stop:
            continue
        raise AssertionError("Incomplete input was accepted.")
    stamp = "2026-12-01T23:00:00-06:00"
    assert transform(stamp, {"format": "iso-calendar"}, {}) == "2026-12-01"
    readback = {"schema": "decision-readback/1"}
    assert list(packet_matches("approval-graph/readback.json", None, readback)) == [
        ("approval-graph", "readback.json")]
    assert not list(packet_matches("contacts.csv", ["Id", "AccountId"], None))


def check():
    import_boundaries()
    rules = policy(ROOT / "examples/operating-policy.json")
    cut = datetime.fromisoformat("2026-12-24T16:52:00-06:00")
    due = deadline("2026-12-24T16:50:00-06:00", cut, rules)
    assert due.isoformat() == "2026-12-28T09:20:00-06:00"
    with TemporaryDirectory() as tmp:
        base = Path(tmp)

        def snapshot(name, when="2026-12-01"):
            args = Namespace(folder=ROOT / "examples" / name, out=base / Path(name).name,
                             at=when + "T08:00:00-06:00", plan=None, prepare=None)
            workspace(args)
            return args.out

        renewal = snapshot("renewal")
        result = run(Namespace(folder=renewal, recipe="renewal", out=base / "run", exports=None, only=None))
        assert result["state"] == "UNVERIFIED"
        day = brief(load(renewal), "S1", 10, True)
        assert [(row["record"], row["due"]) for row in day["priorities"]] == [
            ("A12", "2026-11-03"), ("A11", "2026-12-26")]
        metrics = read_run(base / "run", renewal)["checks"]["renewal"]["metrics"]
        assert metrics["Past notice"] == metrics["Missing terms"] == metrics["Due soon"] == "1"
        folder = snapshot("workspace")
        try:
            read_run(base / "run", folder)
        except Stop:
            pass
        else:
            raise AssertionError("A different cut must reject this receipt.")
        graph = load(folder)
        prior = load(snapshot("desk/earlier", "2026-11-24"))
        totals = bridge(prior["records"]["deals"], graph["records"]["deals"])
        assert totals["EUR"]["change"] == -50000
        assert totals["USD"]["ending"] - totals["USD"]["opening"] == 1420000
        rows = propose(graph, agenda(graph, None), None, None)
        args = Namespace(folder=folder, out=base / "initial", scope="central", owner=None,
                         previous=None, updates=None)
        save(args, graph, rows)
        draft = next(r for r in rows if r["status"] == "DRAFT")
        args.previous, args.out, args.updates = args.out, base / "reviewed", base / "review.csv"
        write(args.updates, csv_bytes(UPDATE, [
            [draft["proposal_id"], draft["revision"], state, "R1", f"2026-12-01T{hour}:00:00-06:00", "E1"]
            for hour, state in [(10, "ACCEPTED"), (11, "COMPLETED")]]))
        save(args, graph, rows)
        attach(args.out, folder, None, rows)
        assert draft["status"] == "HOLD" and draft["decision"] == "COMPLETED"

        # Row numbers are useful evidence, but sorting alone cannot renew completed work.
        record = graph["records"][draft["table"]][draft["record"]]
        record["source"]["row"] += 5
        revised = propose(graph, agenda(graph, None), None, None)
        matched = next(v for v in revised if v["proposal_id"] == draft["proposal_id"])
        assert matched["revision"] != draft["revision"] and matched["substance"] == draft["substance"]
        record["owner"] = "S9"
        changed = propose(graph, agenda(graph, None), None, None)
        assert next(v["substance"] for v in changed if v["proposal_id"] == draft["proposal_id"]) != draft["substance"]

        inbox = base / "inbox"
        inbox.mkdir()
        write(inbox / "accounts.csv", b"Account ID,OwnerId\nA1,S1\n")
        write(inbox / "contacts.csv", b"Id,AccountId\nC1,A1\nC2,A1\n")
        write(inbox / "leads.csv", b"Lead ID,Contact ID,OwnerId,Status,Due at,Do not contact\nL1,C1,S1,new,2026-12-01,true\n")
        write(inbox / "deals.csv", b"Deal ID,Contact ID,Stage,OwnerId\nD1,C1,open,S1\nD2,C2,open,S1\n")
        workspace(Namespace(folder=inbox, out=base / "linked", at=graph["at"], plan=None, prepare=None))
        linked = load(base / "linked")
        assert not linked["issues"]
        assert linked["records"]["deals"]["D1"]["contact_restriction"] == "true"
        assert linked["records"]["deals"]["D2"]["contact_restriction"] != "true"
        actions = propose(linked, agenda(linked, None), None, None)
        assert [(p["record"], p["evidence"]) for p in actions if p["kind"] == "suppress"] == [
            ("C1", "leads.csv · row 2")]


if __name__ == "__main__":
    check()
    print("Team review checks passed.")
