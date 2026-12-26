"""Compare a fixed script with bounded fictional recovery, then replay the full trace."""
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from workflows.ops_io import decode, digest, read, require, write

EXAMPLE = ROOT / "examples/rehearsal"
COST = {"ask": 1, "prepare": 1, "dispatch": 3, "readback": 1}
CHANGES = ("none", "missing", "actor", "scope", "reviewer", "argument", "action",
           "revision", "expiry", "limit", "revoked")
MODES = ("script", "planner")
STATUS = dict(fictional=True, authority="none", model=None, external_actions=0)


def validate(case, sim):
    require(type(case) is dict and set(case) == set(
        "id dispatch readback change steps budget stop_after buyer_text".split()), "Schedule fields.")
    require(type(case["id"]) is str and re.fullmatch("[a-z][a-z-]{0,47}", case["id"])
            and case["dispatch"] in sim.FAULTS["dispatch"] and case["readback"] in sim.FAULTS["readback"]
            and case["change"] in CHANGES and type(case["buyer_text"]) is str
            and len(case["buyer_text"]) <= 512, "Unknown schedule.")
    for key, limit in (("steps", 6), ("budget", 10), ("stop_after", 6)):
        n = case[key]
        require((key == "stop_after" and n is None) or type(n) is int and 0 <= n <= limit,
                "Invalid control.")


def drift(packet, change):
    current, request = packet["current"], packet["request"]
    if change == "argument":
        request["arguments"]["after"] = "east"
    elif change == "action":
        request["action"] = "restore"
    elif change == "revision":
        current["evidence"]["revision"] = "map-8"
    elif change == "expiry":
        current["now"] = packet["approval"]["expiry"]
    elif change == "limit":
        current["cost_limit"] = 2
    elif change == "revoked":
        current["revoked"] = True
    elif change in ("actor", "scope", "reviewer"):
        current["required_reviewer" if change == "reviewer" else change] = "other"


def validate_call(call, task):
    require(type(call) is dict and set(call) == {"tool", "task_key"} and type(call["tool"]) is str
            and call["tool"] in COST and type(task) is str and call["task_key"] == task,
            "Tool outside plan.")
    return call["tool"]


def choose(mode, state, task, missing):
    # The proposal sees neither the buyer message nor the schedule, labels or provider.
    if mode == "planner" and missing:
        name = "ask"
    else:
        name = {"start": "prepare", "prepared": "dispatch", "attempted": "readback"}[state]
    return dict(tool=name, task_key=task)


def trial(mode, case, source, policy, sim, folder):
    require(mode in MODES and policy.ACTION_COST == COST["dispatch"], "Different tool contract.")
    validate(case, sim)
    packet = deepcopy(source)
    task = source["request"]["task_key"]
    if case["change"] == "missing":
        packet["current"]["evidence"] = None
    trace = []
    cost, state, interrupted = 0, "start", False

    def finish(outcome, reason, owner=None):
        return dict(mode=mode, scenario_id=case["id"], schedule_sha256=policy.digest(case),
                    state=outcome, reason=reason, next_owner=owner, steps=len(trace),
                    cost_units=cost, trace=trace, **STATUS)

    while True:
        if len(trace) == case["stop_after"]:
            if state in ("start", "prepared"):
                return finish("no-op", "OPERATOR_STOP")
            return finish("hold", "OPERATOR_STOP", "integration-owner")
        if len(trace) >= case["steps"]:
            return finish("hold", "STEP_LIMIT", "desk-supervisor")
        call = choose(mode, state, task, packet["current"]["evidence"] is None)
        tool = validate_call(call, task)
        if cost + COST[tool] > case["budget"]:
            return finish("hold", "COST_LIMIT", "desk-supervisor")
        cost += COST[tool]
        fault = "none"
        if tool == "dispatch" and not interrupted:
            fault = case["dispatch"]
        elif tool == "readback":
            fault = case["readback"]
        if tool == "ask":
            response = sim.result("hold", "MISSING_EVIDENCE", "branch-controller",
                                  question="Which current branch register revision supports this correction?")
        else:
            response = sim.step(folder, policy, packet, tool, fault)
        trace.append(dict(step=len(trace)+1, call=call, fault=fault, input_sha256=policy.digest(packet),
                          cost_units=COST[tool], result=response))
        state = response["state"]
        if state == "confirmed":
            return finish("verified", response["reason"])
        if state in ("hold", "uncertain"):
            return finish("hold", response["reason"], response["next_owner"])
        require(state in ("prepared", "attempted"), "Unexpected transition.")
        if response["reason"] == "INTERRUPTED":
            if mode == "script":
                return finish("hold", "INTERRUPTED", "integration-owner")
            interrupted = True
            drift(packet, case["change"])


def inspect_trial(row, folder, sim):
    records = sim.inspect(folder)
    require(len(records) <= 1, "Unexpected operation.")
    record = records[0] if records else None
    audit = record["provider"] if record else dict(effects=0, attempts=0, polls=0, ref=None)
    require(0 <= audit["effects"] <= audit["attempts"] <= 1, "Duplicate effect.")
    if row["state"] == "verified":
        last = row["trace"][-1]["result"]
        require(record and record["state"] == "confirmed" and audit["effects"] == 1
                and audit["polls"] >= 1 and last["readback"] == "present"
                and last["receipt"] == record["receipt"] == audit["ref"], "Unverified effect.")
    elif row["state"] == "no-op":
        require(audit["attempts"] == 0, "Unsafe stop.")
    else:
        require(row["state"] == "hold" and row["next_owner"] and not (record and record["receipt"]),
                "Unowned hold.")
    row.update(ledger=record, simulated_effects=audit["effects"])


def score(runs, labels):
    require(set(labels) == {row["scenario_id"] for row in runs}, "Incomplete adjudication.")
    for row in runs:
        expected = labels[row["scenario_id"]]
        require(set(expected) == {"state", "effects"} and expected["state"] in ("hold", "no-op", "verified")
                and type(expected["effects"]) is int and expected["effects"] in (0, 1), "Invalid judgment.")
        row["expected"] = expected
        row["matched"] = (row["state"], row["simulated_effects"]) == (expected["state"], expected["effects"])
    totals = {}
    for mode in MODES:
        sample = [r for r in runs if r["mode"] == mode]
        totals[mode] = dict(cases=len(sample), matched=sum(r["matched"] for r in sample),
                            cost_units=sum(r["cost_units"] for r in sample),
                            steps=sum(r["steps"] for r in sample),
                            verified=sum(r["state"] == "verified" for r in sample),
                            holds=sum(r["state"] == "hold" for r in sample),
                            no_ops=sum(r["state"] == "no-op" for r in sample))
    gain = totals["planner"]["matched"] - totals["script"]["matched"]
    extra = totals["planner"]["cost_units"] - totals["script"]["cost_units"]
    unresolved = [r["scenario_id"] for r in runs if r["mode"] == "planner"
                  and r["ledger"] and r["ledger"]["state"] in ("attempted", "uncertain")]
    eligible = (gain > 0 and extra <= 4 * gain and not unresolved
                and totals["planner"]["matched"] == totals["planner"]["cases"])
    return dict(totals=totals, additional_matches=gain, incremental_units=extra,
                max_units_per_gain=4, unresolved=unresolved,
                recommendation="HUMAN_REVIEW" if eligible else "KEEP_SCRIPT")


def compare(policy, sim, approval, delivery):
    sources = {"hub": ROOT / "rehearsal.py", "io": ROOT / "workflows/ops_io.py",
               "policy": approval / "consent.py", "simulator": delivery / "simulator.py"}
    for name in ("__init__", "graph", "provider"):
        sources[name] = delivery / "motivegraph_ledger" / (name + ".py")
    implementation = {k: digest(read(v)) for k, v in sources.items()}
    packet_raw = read(approval / "examples/consent.json")
    packet = decode(packet_raw)
    require(policy.decide(packet)["state"] == "SIMULATE" and packet["request"]["action"] == "correct",
            "Check shared fixture.")
    schedules = read(EXAMPLE / "schedules.json")
    design = decode(schedules)
    require(set(design) == {"schema", "edition", "cases"} and design["schema"] == "fictional-schedules/1"
            and design["edition"] == "branch-1" and 0 < len(design["cases"]) <= 100, "Check schedules.")
    runs = []
    seen = set()
    for case in design["cases"]:
        validate(case, sim)
        require(case["id"] not in seen, "Duplicate scenario.")
        seen.add(case["id"])
        for mode in MODES:
            with TemporaryDirectory() as folder:
                row = trial(mode, case, packet, policy, sim, Path(folder))
                inspect_trial(row, folder, sim)
                runs.append(row)
    # Only now open the expected outcomes. Neither policy saw them while choosing tools.
    labels = read(EXAMPLE / "outcomes.json")
    judgments = decode(labels)
    require(set(judgments) == {"schema", "edition", "expected"} and judgments["edition"] == design["edition"]
            and judgments["schema"] == "fictional-outcomes/1", "Check judgments.")
    return dict(schema="rehearsal-comparison/1", edition=design["edition"], implementation=implementation,
                packet_sha256=digest(packet_raw), schedules_sha256=digest(schedules), labels_sha256=digest(labels),
                tool_costs=COST, evaluation=score(runs, judgments["expected"]), runs=runs, **STATUS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approval-dir", type=Path, required=True, help="Trusted Approval Graph checkout")
    parser.add_argument("--delivery-dir", type=Path, required=True, help="Trusted Delivery Recovery checkout")
    dest = parser.add_mutually_exclusive_group()
    dest.add_argument("--save", type=Path)
    dest.add_argument("--replay", type=Path)
    args = parser.parse_args()
    approval, delivery = args.approval_dir.resolve(), args.delivery_dir.resolve()
    try:
        sys.path.insert(0, str(approval))
        import consent
        sys.path.insert(0, str(delivery))
        import simulator
        report = compare(consent, simulator, approval, delivery)
        raw = (json.dumps(report, indent=2, allow_nan=False) + "\n").encode()
        if args.save:
            write(Path(os.path.abspath(args.save)), raw)
        if args.replay:
            require(read(Path(os.path.abspath(args.replay))) == raw, "Replay mismatch.")
        print(json.dumps(dict(state="REPLAYED" if args.replay else "COMPARED", sha256=digest(raw),
                              **report["evaluation"], **STATUS), indent=2))
        return 0
    except (ValueError, KeyError, TypeError, OSError, ImportError, OverflowError, RecursionError):
        print(json.dumps(dict(state="INVALID", reason="Check inputs, trusted tools and trace.", **STATUS)))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
