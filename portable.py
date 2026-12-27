"""Local R-17 tool registry. Use list, call NAME with JSON on stdin, stdio, or experiment."""
from dataclasses import dataclass
from pathlib import Path
import sqlite3
import sys
from typing import Callable

ROOT = Path(__file__).resolve().parent
DELIVERY = ROOT.parents[1] / "MotiveGraph" / "delivery-recovery"
sys.path.insert(0, str(ROOT))
from workflows import tool_stdio


def load_flow():
    # The operator trusts this source layout. No request supplies a filename or module.
    source = DELIVERY / "reviewed_flow.py"
    if source.resolve(strict=True) != source or not source.is_file():
        raise ValueError
    sys.path.insert(0, str(DELIVERY))
    import reviewed_flow
    return reviewed_flow


def result(state, reason, owner=None, **facts):
    return dict(schema="local-decision/1", fictional=True, authority="none", external_actions=0,
                state=state, reason=reason, next_owner=owner, refused=state in ("hold", "invalid"),
                facts=facts)


def invalid(reason):
    return result("invalid", reason, "tool-owner")


def lookup(case):
    plan = flow.compile_plan(case)
    packet = plan.snapshot()
    evidence = packet["current"]["evidence"]
    decision = flow.consent.decide(packet)
    args = packet["request"]["arguments"]
    return result("eligible" if decision["state"] == "SIMULATE" else "hold",
                  decision["reason"], decision["next_owner"], case=case, deal=args["deal"],
                  observed=evidence["branch"] if evidence else None, proposed=args["after"],
                  revision=evidence["revision"] if evidence else None,
                  required_revision=packet["request"]["evidence_revision"])


def explain(case):
    report = lookup(case)
    report["facts"]["explanation"] = {
        "MATCH": "Current evidence and review match. Only the fictional rehearsal is eligible.",
        "STALE_EVIDENCE": "The observed revision differs from the reviewed one. Recheck the register.",
        "MISSING_EVIDENCE": "Ask the branch controller for the reviewed register entry.",
        "NO_CONSENT": "The grant was revoked. A replacement snapshot cannot authorize this run.",
    }[report["reason"]]
    return report


def compare(case, baseline):
    report, reference = lookup(case), lookup(baseline)
    facts, prior = report["facts"], reference["facts"]
    changes = [key for key in prior if key != "case" and facts[key] != prior[key]]
    if report["reason"] != reference["reason"]:
        changes.append("reason")
    facts.update(baseline=prior, baseline_reason=reference["reason"], changed=changes)
    return report


def simulate(case):
    report = lookup(case)
    outcome = flow.preview(case)
    for key in ("state", "reason", "next_owner", "refused"):
        report[key] = outcome[key]
    for key in ("ledger", "dispatches", "attempts", "effects"):
        report["facts"][key] = outcome[key]
    return report


@dataclass(frozen=True)
class Tool:
    description: str
    parameters: tuple[str, ...]
    handler: Callable

    def describe(self, name):
        fields = {key: dict(type="string", enum=list(flow.CASES)) for key in self.parameters}
        return dict(name=name, description=self.description,
                    inputSchema=dict(type="object", properties=fields, required=list(fields),
                                     additionalProperties=False),
                    annotations=dict(readOnlyHint=True, openWorldHint=False))

    def accepts(self, arguments):
        return (type(arguments) is dict and set(arguments) == set(self.parameters)
                and all(type(value) is str and value in flow.CASES for value in arguments.values()))


TOOLS = {
    "evidence_lookup": Tool("Look up the fictional R-17 register entry and initial decision.", ("case",), lookup),
    "explain": Tool("Explain the initial R-17 consent gate.", ("case",), explain),
    "compare": Tool("Compare two initial snapshots. Return the case decision.", ("case", "baseline"), compare),
    "simulate": Tool("Rehearse R-17 to its final decision in memory.", ("case",), simulate),
}


def discover():
    return dict(tools=[tool.describe(name) for name, tool in TOOLS.items()])


def call(name, arguments):
    tool = TOOLS.get(name) if type(name) is str else None
    if not tool:
        return invalid("UNKNOWN_TOOL")
    if not tool.accepts(arguments):
        return invalid("INVALID_ARGUMENTS")
    try:
        report = tool.handler(**arguments)
        if len(tool_stdio.encode(report)) > 2048:
            return invalid("RESULT_LIMIT")
        return report
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, sqlite3.Error):
        return invalid("CHECK_EVIDENCE")


REVIEW_NOTES = {
    "MISSING_EVIDENCE": "Request the register entry.",
    "STALE_EVIDENCE": "Reconcile the revised entry.",
    "NO_CONSENT": "Keep the grant withdrawn.",
    "CHECK_PROVIDER": "Investigate the original attempt without resubmission.",
    "RETRY_LIMIT": "Check the dispatch interruption.",
}


def experiment():
    """Run the same schedules. Scripted reviewers can request context only on holds."""
    runs = []
    for case in flow.CASES:
        for mode in ("fixed", "planner", "reviewer"):
            trace = []

            def select(name, **extra):
                trace.append(name)
                return call(name, dict(case=case, **extra))

            note = None
            if mode == "fixed":
                answer = select("simulate")
            else:
                answer = select("evidence_lookup")
                if answer["refused"]:
                    answer = select("explain")
                else:
                    answer = select("simulate")
                if mode == "reviewer" and answer["state"] == "hold":
                    # The reviewer asks what changed. A clean initial comparison
                    # cannot clear a subsequent interruption or revocation.
                    context = select("compare", baseline="ordinary")
                    note = dict(owner=answer["next_owner"], changed=context["facts"].get("changed"),
                                request=REVIEW_NOTES[answer["reason"]])
            runs.append(dict(mode=mode, case=case, calls=trace, state=answer["state"],
                             reason=answer["reason"], next_owner=answer["next_owner"],
                             refused=answer["refused"], effects=answer["facts"].get("effects", 0),
                             review=note))
    scores = {mode: sum(len(row["calls"]) for row in runs if row["mode"] == mode)
              for mode in ("fixed", "planner", "reviewer")}
    decisions = {(r["case"], r["state"], r["reason"], r["next_owner"], r["refused"], r["effects"])
                 for r in runs}
    tied = len(decisions) == len(flow.CASES) and all(r["state"] != "invalid" for r in runs)
    return dict(fictional=True, model=None, external_actions=0, calls=scores,
                recommendation="KEEP_FIXED" if tied else "REVIEW", runs=runs)


def main(args):
    if args == ["stdio"]:
        return tool_stdio.serve(sys.stdin.buffer, sys.stdout.buffer, discover, call, invalid)
    if args == ["list"]:
        report = discover()
    elif args == ["experiment"]:
        report = experiment()
    elif len(args) == 2 and args[0] == "call":
        try:
            report = call(args[1], tool_stdio.decode(sys.stdin.buffer.read(tool_stdio.LIMIT + 1)))
        except (ValueError, RecursionError):
            report = invalid("INVALID_ARGUMENTS")
    else:
        report = invalid("USAGE")
    sys.stdout.buffer.write(tool_stdio.encode(report) + b"\n")
    return 2 if report.get("state") == "invalid" else 3 if report.get("refused") else 0


try:
    flow = load_flow()
except (ImportError, OSError, ValueError, RuntimeError):
    if __name__ != "__main__":
        raise
    sys.stderr.buffer.write(tool_stdio.encode(invalid("CHECK_SOURCES")) + b"\n")
    raise SystemExit(2)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
