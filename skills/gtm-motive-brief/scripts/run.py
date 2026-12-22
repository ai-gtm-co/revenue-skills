"""Run the same context engine as the Motive Graph reference."""
from pathlib import Path as _SkillPath
import sys as _local_sys
_local_sys.path.insert(0, str(_SkillPath(__file__).resolve().parent))
from motivegraph import Invalid, MotiveGraph
from skillio import Input, command, fields


def run(data, cut):
    fields(cut, "case purpose known effective")
    try:
        return MotiveGraph(data).project(**cut)
    except Invalid as err:
        raise Input(str(err)) from err


if __name__ == "__main__":
    raise SystemExit(command(run, "context.json", "cut.json"))
