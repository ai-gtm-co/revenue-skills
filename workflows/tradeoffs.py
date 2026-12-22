"""Stress a checked local proposal while preserving the evidence and all committed work."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import capacity
import desk
from library import rt

DESKS = (*capacity.DESKS, *desk.evidence.DESKS, *desk.timing.DESKS)

# Compare one policy at a time. Never edit the source history, customer grants or campaign copy.
SENSITIVITY = {
    "intake": [
        ("deadline-queue", "budget_min", (0, 5, 7, 11, 17, 22), "{} staffed minutes"),
    ],
    "adjustments": [
        ("touch-window", "lookback_min", (119, 40), "Look back {} minutes"),
        ("report-reopening", "threshold_minor", (200, 201), "Review from {} minor units"),
        ("report-reopening", "window_min", (249, 250), "Review up to {} minutes"),
    ],
    "vintages": [
        ("rate-vintage", "ttl_min", (50, 51), "Expire rates at {} minutes"),
        ("forecast-inclusion", "floor_bps", (7000, 7001), "Require {} bps"),
        ("hindsight-check", "tolerance_minor", (19, 20), "Allow a gap of {} minor units"),
    ],
    "dispatches": [
        ("shipment-grain", "min_fill_bps", (5000, 5001), "Require {} bps filled"),
        ("feed-closure", "buffer_min", (1, 21), "Wait for {} more minutes of coverage"),
        ("feed-closure", "ttl_min", (18, 19), "Expire feed checks at {} minutes"),
    ],
    "research": [
        ("research-queue", "minutes", (0, 25, 35, 45), "{} research minutes"),
        ("source-refresh", "valid_days", (5,), "Refresh at {} days"),
        ("signal-lineage", "minimum_origins", (3,), "{} independent origins"),
    ],
    "positioning": [
        ("feature-scope", "ceiling_bps", (2000, 2400, 2401, 8000), "Rollout cap {} bps"),
        ("claim-math", "minimum_base", (51, 101), "At least {} per period"),
    ],
    "enablement": [
        ("reader-access", "minimum_days", (3, 4, 9), "Require {} days of access"),
        ("answer-reuse", "max_days", (4, 10, 11), "Recite at {} days"),
    ],
    "references": [
        ("reference-rights", "buffer_days", (3,), "{} day rights buffer"),
        ("reference-fit", "minimum_fit", (81, 85), "Minimum fit {}"),
        ("outcome-basis", "minimum_tasks", (41,), "At least {} tasks"),
        ("advocate-load", "team_limit", (0, 1), "Contact cap {}"),
    ],
}


def alternatives(name, data, baseline):
    """Yield one controlled change at a time. Source files and registers remain untouched."""
    if name in SENSITIVITY:
        for unit, parameter, values, text in SENSITIVITY[name]:
            for value in values:
                if value != data[unit]["parameters"][parameter]:
                    yield text.format(value), parameter, value
    elif name == "presales":
        for slot in sorted(data["slot-obligations"]["tables"]["slots"], key=lambda x: x["id"]):
            if slot["available"]:
                # The checked baseline has already excluded ambiguous and conflicting obligations.
                yield "Close " + slot["id"], "withdraw", slot["id"]
    elif name == "placements":
        cap = data["campaign-portfolio"]["parameters"]["ceiling_minor"]
        next_step = baseline["metrics"]["extra_budget_minor"]
        total = sum(r["spend_minor"] for r in data["campaign-portfolio"]["tables"]["packages"])
        ceilings = {0, cap//2, cap*3//4, total}
        if next_step is not None:
            ceilings |= {cap+next_step-1, cap+next_step}
        for value in sorted(ceilings - {cap}):
            if value <= 10**10:
                yield f"Ceiling {value}", "ceiling_minor", value
    elif name == "concessions":
        current = data["retention-portfolio"]["parameters"]["weight_a_bps"]
        for weight in sorted({0, 2500, 5000, 7500, 10000} - {current}):
            yield f"Scenario A at {weight//100}%", "weight_a_bps", weight
        slots = data["retention-portfolio"]["parameters"]["review_slots"]
        if slots:
            yield "One fewer review", "review_slots", slots-1
        for row in sorted(data["renewal-exposure"]["tables"]["forecast"], key=lambda x: x["id"]):
            if row["status"] == "open":
                yield "If " + row["id"] + " churns", "lost_renewal", row["id"]
    else:
        yield "Protect the fallback", "protect", None
        yield "Omit all weights", "unweighted", None


def revise(name, data, change):
    item = deepcopy(data)
    label, setting, value = change
    if name in SENSITIVITY:
        unit, = [k for k, field, values, _ in SENSITIVITY[name] if field == setting and value in values]
        item[unit]["parameters"][setting] = value
    elif setting == "withdraw":
        rt.index(item["slot-obligations"]["tables"]["slots"])[value]["available"] = False
    elif setting == "ceiling_minor":
        item["campaign-portfolio"]["parameters"][setting] = value
    elif setting in ("weight_a_bps", "review_slots"):
        item["retention-portfolio"]["parameters"][setting] = value
    elif setting == "lost_renewal":
        observed = rt.index(item["renewal-exposure"]["tables"]["forecast"])
        observed[value].update(status="churned", replacement_minor=0)
    elif name == "clarifications":
        for case in item["clarification-value"]["tables"]["cases"]:
            if setting == "protect":
                if case["start_min"] < case["standard_until"]:
                    case["minimum_minor"] = max(case["minimum_minor"], case["standard_minor"])
            elif setting == "unweighted":
                case.update(yes=None, no=None, silence=None)
    return item


def plan(name, result):
    if name == "intake":
        chosen = [r for r in result["trace"] if r["values"]["selected"]]
        return [r["id"] + " / PREPARE" for r in sorted(chosen, key=lambda r: r["values"]["rank"])]
    if name in SENSITIVITY:
        return [row["id"] + " / " + (row["values"]["selected"] if name == "references" else row["action"])
                for row in result["trace"] if row["values"]["selected"]]
    if name == "presales":
        return [r["values"]["selected"] for r in result["trace"] if r["values"]["selected"]]
    if name == "placements":
        return [r["id"] for r in result["trace"] if r["values"]["selected"]]
    if name == "concessions":
        return [r["id"] for r in result["trace"] if r["values"]["weighted"]]
    return [r["id"] for r in result["trace"] if r["action"] in ("REVIEW_PREMIUM", "REVIEW_STANDARD")]


def analyze(name, data):
    baseline = desk.review(name, data)
    if baseline["state"] != "REVIEW":
        return dict(schema="proposal-stress/1", authority="none", external_actions=0,
                    desk=name, state="HOLD", reason="RECONCILE_INPUTS", scenarios=[])
    inputs = [("Current", "baseline", None), *alternatives(name, data, baseline)]
    rows = []
    original = rt.index(baseline["trace"])
    for change in inputs:
        label, setting, value = change
        case = baseline if setting == "baseline" else desk.review(name, revise(name, data, change))
        flags = {flag for check in case["checks"].values() for flag in check["issues"]}
        # A reduced budget can invalidate the supplied manual control. Keep that hold on the control.
        manual = (name == "placements" and flags == {"INFEASIBLE_PROPOSAL"}
                  and not case["linked_exceptions"])
        rt.require((case["state"] == "REVIEW" or manual) and case["metrics"].keys() == baseline["metrics"].keys(),
                   "REVIEW_CHANGED")
        current = rt.index(case["trace"])
        movements = []
        for key in desk.shared(original, current):
            a, b = original[key], current[key]
            previous, selected = a["values"].get("selected"), b["values"].get("selected")
            if a["action"] != b["action"] or previous != selected:
                movements.append(dict(id=key, was=a["action"], now=b["action"],
                                      from_route=previous if name in ("presales", "references") else None,
                                      to_route=selected if name in ("presales", "references") else None))
        primary = plan(name, case)
        protected = ([r["id"] for r in case["trace"] if r["values"]["protected"]]
                     if name == "concessions" else [])
        rows.append(dict(label=label, setting=setting, value=value, plan=primary,
                         state=case["state"], reasons=sorted(flags), downside=protected,
                         changes=movements, metrics=case["metrics"]))
    return dict(schema="proposal-stress/1", authority="none", external_actions=0, desk=name,
                state="REVIEW", as_of=baseline["as_of"], scope=baseline["scope"], currency=baseline["currency"],
                scenarios=rows)


def memo(result):
    if result["state"] == "HOLD":
        return "HOLD | Reconcile all four inputs before comparing assumptions."
    basis = "Local policy comparison" if result["desk"] in SENSITIVITY else result["currency"] + " minor units"
    lines = [result["desk"] + " | " + result["as_of"] + " | " + basis]
    for case in result["scenarios"]:
        labels = [case["label"], " ".join([case["state"], *case["reasons"]]), ", ".join(case["plan"]) or "no selection"]
        if result["desk"] == "concessions":
            labels.append("protected " + (", ".join(case["downside"]) or "none"))
        labels.append("changes " + (", ".join(r["id"] for r in case["changes"]) or "none"))
        lines.append(" | ".join(labels))
        lines.append("  " + "  ".join(f"{k}={v if v is not None else 'withheld'}" for k, v in case["metrics"].items()))
    return "\n".join([*lines, "Conditional comparison only. No reservations, offers, spending or communications."])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("desk", choices=DESKS)
    src = cli.add_mutually_exclusive_group(required=True)
    src.add_argument("--demo", action="store_true", help="Use the fully reconciled fictional edition")
    src.add_argument("--read", type=Path, help="Unmodified four-packet CSV directory")
    cli.add_argument("--registers", type=Path, help="Independent controls for --read")
    view = cli.add_mutually_exclusive_group()
    view.add_argument("--warehouse", type=Path, help="Write a new SQLite scenario store")
    view.add_argument("--memo", action="store_true", help="Display the choices and movements")
    args = cli.parse_args()
    if bool(args.read) != bool(args.registers):
        cli.error("--read requires --registers")
    try:
        data = (desk.demo(args.desk, desk.DESKS[args.desk]) if args.demo
                else desk.read(args.desk, args.read, args.registers))
        result = analyze(args.desk, data)
        if args.warehouse:
            from scenario_store import store
            result = store(args.warehouse, result)
        print(memo(result) if args.memo else json.dumps(result, indent=2, sort_keys=True))
    except (ValueError, OSError, TypeError, KeyError, RecursionError):
        cli.error("Check the four source packets, register and new output path before comparing proposals.")


if __name__ == "__main__":
    main()
