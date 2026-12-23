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
from ops_io import Stop, csv_bytes, write
from proposals import agenda, propose
from suite import read_run, run
from workspace import load, workspace


def check():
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


if __name__ == "__main__":
    check()
    print("Team review checks passed.")
