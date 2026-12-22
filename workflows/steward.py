"""Build a check's roster from a separately held membership extract and scope declaration."""
import argparse
import csv
from io import StringIO
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from local_paths import local_path
from exports import TYPED, write
from library import plain, rt, skill


def assemble(name, scope, roster):
    rt.require(name in TYPED, "TYPED_ONLY")
    control = skill(name)[1]["properties"]["control"]
    rt.require(type(scope) is dict and scope.keys() == control["properties"].keys() - {"expected_ids"}, "SCOPE")
    rt.require(scope["complete"] is True and type(scope["source"]) is type(scope["reference"]) is str
               and scope["reference"].casefold() != scope["source"].casefold(), "INDEPENDENT_CONTROL")
    expected = {table: set() for table in control["properties"]["expected_ids"]["properties"]}
    with plain(roster).open("rb") as stream:
        raw = stream.read(rt.LIMIT+1)
    rt.require(len(raw) <= rt.LIMIT, "LIMIT")
    reader = csv.reader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    rt.require(next(reader, []) == ["table", "id"], "HEADER")
    for number, row in enumerate(reader, 2):
        rt.require(len(row) == 2 and row[0] in expected and row[1] not in expected[row[0]], "ROW_" + str(number))
        expected[row[0]].add(row[1])
    result = dict(scope, expected_ids={k: sorted(v) for k, v in expected.items()})
    rt.validate(result, control)
    rt.require(result["as_of"] <= result["valid_through"], "CONTROL_EXPIRED")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill")
    for field in ("scope", "members", "out"):
        parser.add_argument("--"+field, type=local_path, required=True)
    args = parser.parse_args()
    try:
        result = assemble("gtm-" + args.skill.removeprefix("gtm-"), rt.load(plain(args.scope)), args.members)
        write(args.out, result)
        print(json.dumps(dict(state="REVIEW", tables=len(result["expected_ids"]),
                              authority="none", external_actions=0)))
        return 0
    except (csv.Error, ValueError, TypeError, OSError, KeyError, RecursionError) as exc:
        issue = str(exc) if isinstance(exc, rt.Hold) else "CHECK_SCOPE_ROSTER_AND_NEW_PATH"
        print(json.dumps(dict(state="UNVERIFIED", error=issue)))
        return 4


if __name__ == "__main__":
    raise SystemExit(main())
