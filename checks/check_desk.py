"""Replay the fictional desk, including a stale selection and a tied allocation."""
from argparse import Namespace
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "workflows"))
import impact
import proposals
from ops_io import Stop, write
from workspace import load, workspace


def check():
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        examples = ROOT / "examples/desk"
        workspace(Namespace(folder=ROOT / "examples/workspace", out=folder / "cut",
                            at="2026-12-01T08:00:00-06:00", plan=None, prepare=None))
        graph = load(folder / "cut")
        values = impact.evaluate(graph, examples / "assumptions.csv", None, 1)
        deals = {d["deal"]: d for d in values["deals"]}
        assert deals["D11"]["advantage"] == "1818.00"
        assert deals["D11"]["swap_gap"] == "366.00" and deals["D13"]["decision"] == "RESERVE"
        assert deals["D12"]["decision"] == "HOLD" and deals["D14"]["decision"] == "WAIT"
        tied = folder / "tie.csv"
        write(tied, (examples / "assumptions.csv").read_bytes().replace(b"32,240,180", b"32,240,546"))
        assert impact.evaluate(graph, tied, None, 1)["allocation"][0]["cutoff_tie"]

        def drafts():
            return proposals.propose(graph, proposals.agenda(graph, None), None, examples / "edits.csv")

        rows = drafts()
        assert len(rows) == 13 and sum(r["status"] == "HOLD" for r in rows) == 2
        assert not any(r["kind"] == "task" and r["record"] in ("T12", "D12") for r in rows)
        edit = next(r for r in rows if r["kind"] == "change" and r["status"] == "DRAFT")
        selection = folder / "selection.json"
        write(selection, dict(schema="desk-selection/1", cut=graph["at"], items=[{k: edit[k] for k in ("proposal_id", "revision")}]))
        assert proposals.selected(drafts(), selection, graph["at"]) == [edit]
        graph["records"]["deals"]["D11"]["amount_minor"] = "2300000"
        try:
            proposals.selected(drafts(), selection, graph["at"])
        except Stop as error:
            assert "changed" in str(error)
        else:
            raise AssertionError("Stale selection was accepted.")
    print("Passed comparative contribution, tie handling, restrictions and stale-selection checks.")


if __name__ == "__main__":
    check()
