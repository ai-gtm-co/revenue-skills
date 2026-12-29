"""Check both stages of every connected recovery example offline.

Run python -I -B -S checks/check_route_coverage.py from Revenue Skills with
Python 3.12+, Node.js 22.18+ and all nine pinned companions installed locally.
Use --tools-dir PATH for a different sibling parent or ../.. for owner folders.
"""
import argparse
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import connect
import replay
from agent import Problem, absolute, decode, read
from route_evidence import digest


class Example(NamedTuple):
    case: str
    case_id: str
    focus: str
    count: int
    states: tuple[str, str]
    steps: dict[str, tuple[str, str]]


# One recovery case per route, observed twice. Count tool decisions per stage.
# The same branch appears on three routes, so identity includes the route.
BRANCH = "deal-e9e4bb2e0402636c"
HELD = ("HOLD", "HOLD")
RECOVERED = ("UNVERIFIED", "HOLD")
REVIEW = ("REVIEW", "REVIEW")
EXPECTED = {
    "correction": Example("decision-22", BRANCH, "approval-graph", 3, RECOVERED, {
        "deal-triage": HELD, "approval-graph": RECOVERED, "delivery-recovery": REVIEW}),
    "inbound": Example("L4", BRANCH, "lead-routing", 2, HELD, {
        "lead-routing": HELD, "approval-graph": HELD}),
    "outbound": Example("E2", "outbound-sample", "sales-claim-checker", 3, RECOVERED, {
        "sales-claim-checker": RECOVERED, "reply-desk": HELD, "delivery-recovery": REVIEW}),
    "pipeline": Example("nov-13", "pipeline-sample", "weekly-close", 3, RECOVERED, {
        "crm-diff": HELD, "weekly-close": RECOVERED, "forecast-backtest": HELD}),
    "quality": Example("A5", "quality-sample", "revenue-skills", 3, HELD, {
        "revenue-skills": HELD, "crm-diff": HELD, "weekly-close": HELD}),
    "terms": Example("offer-17", BRANCH, "deal-desk", 2, HELD, {
        "deal-desk": ("HOLD", "REVIEW"), "approval-graph": HELD}),
}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def verify(route, stage, case, context, result):
    expected = EXPECTED[route]
    label = f"{route} {stage}"
    index = ("before", "after").index(stage)
    state, focus, _, evidence, steps = result
    require(case["case"] == expected.case, f"{label} recovery ID")
    require(context["case_id"] == expected.case_id and context["scope"] == "north", f"{label} packet ID")
    require(state == expected.states[index], f"{label} route state {state}")
    require(case["tool"] == focus["tool"] == expected.focus, f"{label} focus")
    require(focus["state"] == expected.steps[expected.focus][index], f"{label} focus state")
    require(focus["authority"] == "none" and focus["external_actions"] == 0, f"{label} authority")
    require(re.fullmatch("[0-9a-f]{64}", evidence or ""), f"{label} missing evidence")
    require(len(steps) == expected.count, f"{label} expected {expected.count} decisions, got {len(steps)}")
    require({step["tool"] for step in steps} == set(expected.steps), f"{label} tool membership")
    for step in steps:
        tool = step["tool"]
        key = "task-" + digest([route, tool, "north", expected.case_id])[:24]
        require(step["task_key"] == key, f"{label} {tool} task ID")
        require(step["state"] == expected.steps[tool][index], f"{label} {tool} state {step['state']}")
        require(re.fullmatch("[0-9a-f]{64}", step.get("receipt_sha256") or ""), f"{label} {tool} receipt")


def negative_checks(base, packet, context, result):
    # Keep the same number of decisions and the same statuses for a different ID.
    swapped = dict(context, case_id=EXPECTED["quality"].case_id)
    try:
        verify("pipeline", "after", replay.CASES["pipeline"], swapped, result)
    except AssertionError as error:
        require(str(error) == "pipeline after packet ID", str(error))
    else:
        raise AssertionError("Accepted an unrelated case ID")

    # Drop the forecast decision while preserving the route and focus HOLDs.
    remaining = [step for step in result[-1] if step["tool"] != "forecast-backtest"]
    try:
        verify("pipeline", "after", replay.CASES["pipeline"], context, (*result[:-1], remaining))
    except AssertionError as error:
        require(str(error) == "pipeline after expected 3 decisions, got 2", str(error))
    else:
        raise AssertionError("Accepted a missing decision on a held route")

    # Remove a required input from only the disposable packet.
    (packet / "weekly-close/current.csv").unlink()
    try:
        connect.review(base, "pipeline", packet)
    except Problem as error:
        require(error.data["reason"] == "INPUT_FILE", error.data["reason"])
    else:
        raise AssertionError("Accepted missing close evidence")


def check(base):
    require(set(connect.ROUTES) == set(EXPECTED), "Connected route list changed")
    for route, expected in EXPECTED.items():
        editions = []
        for stage in ("before", "after"):
            with TemporaryDirectory() as work:
                tmp = Path(work)
                result = replay.route_case(route, stage == "after", tmp, base)
                packet = tmp / "packet"
                context = decode(read(packet / "context.json"))
                verify(route, stage, replay.CASES[route], context, result)
                editions.append(result[3])
                if route == "pipeline" and stage == "after":
                    negative_checks(base, packet, context, result)
        require(editions[0] != editions[1], f"{route} unchanged evidence")
        print(f"{route} {expected.case} ({expected.case_id})  {expected.count} decisions per stage  "
              f"{expected.states[0]} -> {expected.states[1]}", flush=True)
    print("All connected examples passed. Swapped ID, dropped decision and missing evidence rejected.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--tools-dir", type=absolute, default=ROOT.parent,
                        help="Parent of the pinned companion folders (default: siblings of Revenue Skills).")
    try:
        check(parser.parse_args().tools_dir)
    except Problem as error:
        raise SystemExit(f"{error.data['reason']} {error.data.get('tool_required', '')} {error.data['next']}")
