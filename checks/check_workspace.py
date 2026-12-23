"""Replay a seller day and a conflicting export locally with no provider access."""
from argparse import Namespace
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "workflows"))
from ops_io import Stop, decode, read
from seller import brief
from workspace import load, workspace


def check():
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        exports = base / "exports"
        shutil.copytree(ROOT / "examples/workspace", exports)

        def run(name, plan=None):
            folder = base / name
            result = workspace(Namespace(folder=exports, out=folder, at="2026-12-01T08:00:00-06:00",
                                         plan=plan, prepare="all" if plan else None))
            return result, load(folder)

        result, graph = run("first")
        assert result["state"] == "REVIEW"
        day = brief(graph, "S1", 2, True)
        assert [x["record"] for x in day["priorities"]] == ["D13", "L11"]
        assert len(day["meetings"]) == 1 and day["meetings"][0]["due"] == "2026-12-01T09:30-06:00"
        assert day["meetings"][0]["workflow_links"][0]["reference"] == "OP11"
        assert "D14" not in brief(graph, "S1", 100, False)
        assert "Do not initiate outreach" in brief(graph, "S1", 100, False)
        plan = base / "first/plan.json"
        run("again", plan)
        assert (base / "again/inputs/weekly-close/current.csv").is_file()
        assert not (base / "again/inputs/weekly-close/control.json").exists()
        tasks = exports / "activities.csv"
        tasks.write_bytes(tasks.read_bytes().replace(b"T11,D11,C11", b"T11,D11,C12"))
        result, graph = run("conflict", plan)
        assert result["state"] == "HOLD" and "T11" not in graph["records"]["activities"]
        assert any(x["issue"] == "CONFLICTING_ACCOUNT" for x in decode(read(base / "conflict/issues.json")))
        tasks.write_bytes(tasks.read_bytes().replace(b"Activity ID", b"Task key"))
        try:
            run("drift", plan)
        except Stop as error:
            assert "drift" in str(error)
        else:
            raise AssertionError("Changed columns were accepted.")
        print("Passed seller scope, meeting time, linked evidence, input preparation and conflict checks.")


if __name__ == "__main__":
    check()
