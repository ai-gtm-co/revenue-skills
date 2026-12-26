"""Replay one fictional intervention and preserve every remaining review requirement."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "workflows")]
import connect
from agent import EXITS, Problem, absolute, decode, read
from ops_io import require
from recipes import renewals
from workspace import load, workspace

CASES = decode(read(ROOT / "examples/recovery.json"))
WINDOW = "2026-12-01T08:00:00-06:00"


def private_json(path, data):
    path.write_text(json.dumps(data, sort_keys=True), encoding="utf-8")


def standalone(name, after, tmp):
    if name == "slot-release":
        unit = ROOT / "skills/gtm-slot-obligations"
        data = read(unit / "examples" / ("repaired.json" if after else "input.json"))
        path = tmp / "check.json"
        path.write_bytes(data)
        result = subprocess.run([sys.executable, "-I", "-B", "-S", "scripts/agent.py", "--input", str(path)],
                                capture_output=True, cwd=unit, timeout=30)
        step = decode(result.stdout)
        require(step["authority"] == "none" and step["external_actions"] == 0
                and EXITS[step["state"]] == result.returncode, "Check booking evidence.")
        facts = step["metrics"]
    else:
        data = read(ROOT / "examples/renewal/accounts.csv")
        if after:
            data = data.replace(b"A13,S2,2027-03-15,,no", b"A13,S2,2027-03-15,30,no")
        source = tmp / "accounts"
        source.mkdir()
        (source / "accounts.csv").write_bytes(data)
        dest = tmp / "day"
        workspace(argparse.Namespace(folder=source, out=dest, at=WINDOW, plan=None, prepare=None))
        step, _ = renewals(load(dest))
        facts = step["receipt"]["decision"]["facts"]
    return step["state"], step, facts, sha256(data).hexdigest(), []


def route_case(name, after, tmp, tools):
    folder = tmp / "packet"
    connect.init(tools, name, folder, strict=name == "terms")
    reference = connect.checkout(tools, "deal-desk") / "examples/reviewed-offer.json" if name == "terms" else None
    edits = {
        "terms": ("deal-desk/policy.json", "policy", "delay", 3),
        "correction": ("approval-graph/register.json", None, "complete", False),
        "inbound": ("controls.json", "lead-routing", "slots", 0),
        "outbound": ("sales-claim-checker/source.json", None, "until", 28),
    }
    if name in edits:
        path, section, field, value = edits[name]
        document = decode(read(folder / path))
        if not after:
            (document[section] if section else document)[field] = value
        private_json(folder / path, document)
    if name == "pipeline" and not after:
        path = folder / "weekly-close/current.csv"
        path.write_bytes(b"".join(row for row in read(path).splitlines(True) if not row.startswith(b"Q-15,")))
    if name == "quality" and after:
        path = folder / "revenue-skills/tables/accounts.csv"
        path.write_bytes(read(path).replace(b"A5,or-104,", b"A5,OR-105,"))
    result = connect.review(tools, name, folder, reference)
    chosen = next(x for x in result["steps"] if x["tool"] == CASES[name]["tool"])
    facts = chosen.get("decision", {}).get("facts", chosen.get("facts", {}))
    return result["state"], chosen, facts, result["receipt"]["evidence_sha256"], result["receipt"]["steps"]


def replay(name, stage, tools):
    case = CASES[name]
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        result = (route_case(name, stage == "after", tmp, tools) if name in connect.ROUTES
                  else standalone(name, stage == "after", tmp))
    state, focus, facts, revision, tasks = result
    key = "task-" + sha256((name + "/" + case["case"]).encode()).hexdigest()[:24]
    # A targeted repair may leave other independent findings in place.
    if not tasks:
        tasks = [dict(tool=case["tool"], state=focus["state"], owner=focus["owner"], next=focus["next"], task_key=key)]
    return dict(schema="decision-replay/1", scenario=name, stage=stage, fictional=True, task_key=key,
                evidence_sha256=revision, state=state, focus=case["tool"], focus_state=focus["state"],
                owner=focus.get("owner") or "Review owner", facts=facts, evidence=case[stage],
                remaining=case["remaining"] if stage == "after" else case["before"],
                next=focus["next"] if stage == "after" else case["after"], tasks=tasks,
                authority="none", external_actions=0)


def brief(data):
    yield f"{data['scenario']} / {data['stage']}  /  {data['state']}"
    yield f"{data['focus']}  {data['focus_state']}  |  {data['owner']}"
    yield data["evidence"]
    yield f"Work item  {data['task_key']}  |  Evidence  {data['evidence_sha256'][:12]}"
    if data["stage"] == "after":
        yield data["remaining"]
    yield "Next  " + data["next"]
    for task in data["tasks"]:
        yield f"  {task['owner'] or 'Review owner'}  |  {task['tool']}  |  {task['state']}"
    yield "Review only. No external action."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=sorted(CASES))
    parser.add_argument("--stage", choices=("before", "after"), required=True)
    parser.add_argument("--tools-dir", type=Path, default=ROOT.parent)
    parser.add_argument("--brief", action="store_true", help="Print the operator summary instead of JSON.")
    args = parser.parse_args()
    try:
        result = replay(args.case, args.stage, absolute(args.tools_dir))
    except (Problem, ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        result = dict(schema="decision-replay/1", state="UNVERIFIED", authority="none", external_actions=0,
                      reason=error.data["reason"] if isinstance(error, Problem) else "CHECK_EXAMPLE_INPUTS",
                      next="Check the pinned companion installation and original examples.")
    if args.brief and "tasks" in result:
        print("\n".join(brief(result)))
    else:
        print(json.dumps(result, indent=2))
    return EXITS[result["state"]]


if __name__ == "__main__":
    raise SystemExit(main())
