"""Join four local decisions at their declared grain. No connector, send, booking or charge."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from library import INVENTORY, ROOT, checked, evaluate, rt
import exports
import play
import capacity
import evidence
import timing
from capacity import shared, source, decision

DESKS = {
    **capacity.DESKS,
    **evidence.DESKS,
    **timing.DESKS,
    "economics": ("effort-budget", "staffing-queue", "rework-drivers", "automation-payback"),
    "journeys": ("audience-transition", "journey-collision", "holdout-integrity", "campaign-margin"),
    "subscriptions": ("contract-ramp", "service-credits", "payment-recovery", "cohort-payback"),
    "backfills": ("schema-impact", "partition-health", "late-arrivals", "backfill-budget"),
}


def demo(desk, revised=()):
    names = DESKS[desk]
    rt.require(set(revised) <= set(names), "UNKNOWN_INPUT")
    packets = {}
    for name in names:
        key = "gtm-" + name
        file = ROOT / "skills" / key / "examples" / ("repaired.json" if name in revised else "input.json")
        checked(file, INVENTORY["units"][key]["files"])
        packets[name] = rt.load(file)
    return packets


def templates(desk, path, revised=()):
    exports.new(path)
    for folder in ("tables", "registers"):
        exports.new(path / folder)
    for name in DESKS[desk]:
        base = path / "tables" / name
        exports.templates("gtm-"+name, base, name in revised)
        # Only the fictional example has supplied matching controls. Never regenerate a real register here.
        (base / "register.json").rename(path / "registers" / (name + ".json"))
    rt.require(read(desk, path / "tables", path / "registers") == demo(desk, revised), "TEMPLATE_DRIFT")


def read(desk, source, controls):
    for path in (source, controls):
        rt.require(path.is_dir() and path.absolute() == path.resolve(strict=True), "INPUT_FOLDER")
    return {k: exports.assemble("gtm-"+k, source/k, controls/(k+".json")) for k in DESKS[desk]}


def economics(data, checks, detail):
    workload, staffing, defects, investment = DESKS["economics"]
    use = source(data, workload, "jobs")
    tickets = source(data, defects, "tickets")
    trace = []
    for key in shared(use, tickets, detail[staffing]):
        time, shift, cause = (detail[k][key] for k in (workload, staffing, defects))
        reasons = time["issues"] + shift["issues"] + cause["issues"]
        spent = use[key]["repair_s"]
        if spent != tickets[key]["expected_s"]:
            reasons.append("REPAIR_LEDGER_MISMATCH")
        if use[key]["status"] == "closed" and tickets[key]["open"]:
            reasons.append("CLOSED_WITH_OPEN_REPAIR")
        vals = dict(active_s=time["values"]["active_s"], repair_s=spent, wait_minutes=use[key]["wait_minutes"],
                    arrival=use[key]["arrival"], placement=shift["values"].get("agent"),
                    planned_wait_min=shift["values"]["wait_min"], late_min=shift["values"].get("late_min"))
        trace.append(decision(key, "RECONCILE" if reasons else "COSTED", reasons, vals))
    labor = checks[workload]["metrics"]
    model = checks[investment]["metrics"]
    supported = not any(r["hold"] for r in trace) and checks[investment]["state"] == "REVIEW"
    totals = dict(known_minor=labor["known_minor"], followup=labor["missing"]+labor["pending"],
                  minutes_unplaced=checks[staffing]["metrics"]["uncovered_min"],
                  payback_months=model["payback_months"] if supported else None,
                  downside_months=model["downside_payback_months"] if supported else None)
    return trace, totals


def journeys(data, checks, detail):
    audience, pressure, quality, money = DESKS["journeys"]
    members = source(data, audience, "members")
    people = source(data, pressure, "people")
    arms = source(data, quality, "assignments")
    outcomes = source(data, money, "outcomes")
    trace = []
    for key in shared(members, people, arms, outcomes):
        expected, queue, audit, gain = (detail[k][key] for k in DESKS["journeys"])
        flags = expected["issues"] + queue["issues"] + audit["issues"] + gain["issues"]
        rt.require(arms[key]["arm"] == outcomes[key]["arm"], "ARM_CHANGED")
        horizon = data[quality]["parameters"]["horizon_days"]
        final = outcomes[key]["final_day"]
        rt.require(not final or rt.days(arms[key]["assigned"], final) >= horizon, "OUTCOME_WINDOW")
        if members[key]["blocked"] != people[key]["blocked"]:
            flags.append("BLOCK_CONFLICT")
        chosen = queue["values"]["selected"]
        if people[key]["blocked"] or members[key]["blocked"]:
            state = "SUPPRESS"
        elif arms[key]["arm"] == "control":
            state = "KEEP_HOLDOUT"
        elif flags:
            state = "CHECK_EVIDENCE"
        elif not expected["values"]["expected"]:
            state = "OUTSIDE_AUDIENCE"
        elif not chosen:
            state = "NO_STEP"
        else:
            state = "REVIEW_STEP"
        vals = dict(move=expected["values"]["move"], arm=arms[key]["arm"], group=audit["values"]["component"],
                    excluded=queue["values"]["excluded"], step=chosen if state == "REVIEW_STEP" else None,
                    contribution_minor=gain["values"]["contribution_minor"])
        trace.append(decision(key, state, flags, vals))
    m = checks[money]["metrics"]
    totals = dict(shortlist=sum(r["action"] == "REVIEW_STEP" for r in trace),
                  protected_controls=sum(r["arm"] == "control" for r in arms.values()),
                  mixed_groups=checks[quality]["metrics"]["mixed_groups"], low_minor=m["low_minor"],
                  high_minor=m["high_minor"], contrast_minor=(m["complete_contrast_minor"]
                  if checks[quality]["state"] == "REVIEW" else None))
    return trace, totals


def subscriptions(data, checks, detail):
    ramp, sla, payments, cohorts = DESKS["subscriptions"]
    base = source(data, ramp, "subscriptions")
    credits = source(data, sla, "subscriptions")
    invoices = source(data, payments, "invoices")
    trace = []
    for key in shared(base, credits, invoices):
        bill, award, receipt = (detail[k][key] for k in (ramp, sla, payments))
        flags = bill["issues"] + award["issues"] + receipt["issues"]
        if credits[key]["base_minor"] != bill["values"]["expected_minor"]:
            flags.append("CREDIT_BASIS")
        if invoices[key]["invoiced_minor"] != base[key]["billed_minor"]:
            flags.append("INVOICE_MISMATCH")
        if invoices[key]["credit_minor"] != credits[key]["credit_minor"]:
            flags.append("CREDIT_MISMATCH")
        payment = receipt["values"]
        state = payment["queue"]
        if flags and state not in ("LOOKUP", "DISPUTED", "HARD_STOP"):
            state = "CHECK_BILL"
        vals = dict(billed_minor=base[key]["billed_minor"], expected_minor=bill["values"]["expected_minor"],
                    proposed_credit_minor=award["values"]["expected_minor"], cash_minor=payment["cash_minor"],
                    open_minor=payment["open_minor"], uncertain=len(payment["lookup"]), disputed=payment["disputed"])
        trace.append(decision(key, state, flags, vals))
    totals = dict(cash_minor=checks[payments]["metrics"]["cash_minor"],
                  uncertain=sum(r["values"]["uncertain"] for r in trace),
                  accounted_open_minor=checks[payments]["metrics"]["open_minor"],
                  manual_minor=sum(r["values"]["open_minor"] for r in trace if r["action"] == "MANUAL_REVIEW"),
                  payback_reversals=checks[cohorts]["metrics"]["reversed"])
    return trace, totals


def backfills(data, checks, detail):
    schema, health, arrivals, plan = DESKS["backfills"]
    cuts, parts = source(data, health, "cuts"), source(data, arrivals, "partitions")
    jobs = rt.index(data[plan]["tables"]["jobs"], "target")
    trace = []
    for key in shared(cuts, parts):
        rt.require(cuts[key]["day"] == parts[key]["business_day"], "CUT_DATE")
        count, close = detail[health][key], detail[arrivals][key]
        flags = count["issues"] + close["issues"]
        job = detail[plan][jobs[key]["id"]] if key in jobs else None
        if job:
            flags += job["issues"]
        elif flags:
            flags.append("NO_REPAIR_TARGET")
        if flags and job and job["values"]["action"] == "VERIFIED":
            flags.append("STALE_RECEIPT")
        if flags and checks[schema]["state"] == "HOLD":
            flags.append("REVIEW_CONTRACT")
        vals = dict(day=cuts[key]["day"], gap_rows=count["values"]["gap"],
                    gap_minor=close["values"]["gap_minor"], delta_minor=close["values"]["delta_minor"],
                    proposed_order=job["values"]["order"] if job else None,
                    plan_state=job["values"]["action"] if job else None)
        trace.append(decision(key, "INVESTIGATE" if flags else "RECONCILED", flags, vals))
    totals = dict(impacted=checks[schema]["metrics"]["affected_outputs"],
                  gross_rows=checks[health]["metrics"]["gross_rows"],
                  gross_gap_minor=checks[arrivals]["metrics"]["gross_gap_minor"],
                  tasks_blocked=checks[plan]["metrics"]["blocked"],
                  proposed_minutes=checks[plan]["metrics"]["minutes_used"])
    return trace, totals


JOIN = {**capacity.JOIN, **evidence.JOIN, **timing.JOIN, "economics": economics, "journeys": journeys, "subscriptions": subscriptions, "backfills": backfills}


def compile_review(desk, data):
    names = DESKS[desk]
    rt.require(data.keys() == set(names), "WRONG_DESK")
    checks = {name: evaluate("gtm-"+name, data[name]) for name in names}
    rt.require(all(r["population"] == "CHECKED" for r in checks.values()), "UNVERIFIED")
    rt.require(len({(x["scope"], x["as_of"], x["currency"]) for x in data.values()}) == 1, "MIXED_CUT")
    details = {name: rt.index(row.pop("records")) for name, row in checks.items()}
    trace, metrics = JOIN[desk](data, checks, details)
    for check in checks.values():
        check["metric_basis"] = "STANDALONE_BEFORE_JOIN"
    exceptions = [r for r in trace if r["hold"]]
    problems = [k for k in names if checks[k]["state"] == "HOLD"]
    queue = [dict(skill=k, owner=checks[k]["owner"], task=checks[k]["next"]) for k in problems]
    if exceptions:
        queue.append(dict(skill=None, owner="review lead", task="Reconcile linked exceptions at the same cutoff."))
    state = "HOLD" if queue else "REVIEW"
    if not queue:
        queue.append(dict(skill=None, owner="review lead", task=play.recipes()[desk]["decision"]))
    origin = data[names[0]]
    return dict(schema="linked-review/1", authority="none", external_actions=0, desk=desk,
                scope=origin["scope"], as_of=origin["as_of"], currency=origin["currency"],
                state=state, population="CHECKED", held_checks=len(problems), linked_exceptions=len(exceptions),
                metric_basis="LINKED_AFTER_RECONCILIATION", metrics=metrics, checks=checks, queue=queue, trace=trace)


def review(desk, data, *, aggregate=False):
    try:
        result = compile_review(desk, data)
    except rt.Hold as err:
        return dict(schema="linked-review/1", desk=desk, state="HOLD", population="UNVERIFIED",
                    authority="none", external_actions=0, reason=str(err), metrics={}, checks={}, queue=[])
    if aggregate:
        result.pop("trace")
        result.pop("scope")
        for check in result["checks"].values():
            check.pop("scope")
    return result


def compare(before, after):
    rt.require(all(r["population"] == "CHECKED" for r in (before, after)), "UNVERIFIED")
    rt.require(all(before[k] == after[k] for k in ("desk", "scope", "currency")), "INCOMPATIBLE")
    a, b = rt.index(before["trace"]), rt.index(after["trace"])
    ids = shared(a, b)
    return dict(before=before["state"], after=after["state"], matched=len(ids),
                resolved=[k for k in ids if a[k]["hold"] and not b[k]["hold"]],
                new=[k for k in ids if not a[k]["hold"] and b[k]["hold"]],
                changed=[k for k in ids if a[k]["action"] != b[k]["action"]],
                metrics={k: [v, after["metrics"][k]] for k, v in before["metrics"].items()})


def memo(result):
    if result["population"] != "CHECKED":
        return "HOLD | Unverified inputs | " + result["reason"]
    first = result["queue"][0]
    out = [f'{result["desk"]} | {result["as_of"]} | {result["state"]} | {result["currency"]} minor units',
           f'{result["held_checks"]} checks held | {result["linked_exceptions"]} linked records to inspect']
    out.extend(" ".join([k.replace("_", " ").capitalize().ljust(26), "withheld" if v is None else str(v)])
               for k, v in result["metrics"].items())
    out.append(first["owner"] + " | " + first["task"])
    out.append("Linked measures after reconciliation. Use the full report for choices by ID.")
    out.append("For review only. No actions taken.")
    return "\n".join(out)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("desk", choices=DESKS)
    source = cli.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--templates", type=Path, help="Create editable fictional files in a new folder")
    source.add_argument("--read", type=Path, help="Parent directory of the four CSV inputs")
    cli.add_argument("--registers", type=Path, help="Directory of independent population controls")
    edits = cli.add_mutually_exclusive_group()
    edits.add_argument("--corrected", action="store_true", help="Use all four alternative inputs")
    edits.add_argument("--replace", nargs="+", help="Substitute specific fictional inputs by short skill name")
    views = cli.add_mutually_exclusive_group()
    views.add_argument("--aggregate", action="store_true")
    views.add_argument("--memo", action="store_true")
    views.add_argument("--trace", help="Select one linked ID after checking the entire input")
    views.add_argument("--compare", action="store_true", help="Compare with the original fictional example")
    views.add_argument("--warehouse", type=Path, help="Save the review to a new local SQLite file")
    cli.add_argument("--strict", action="store_true",
                     help="Return 3 for a hold, 4 for unverified evidence and 5 for unavailable files")
    args = cli.parse_args()
    desk = args.desk
    revised = DESKS[desk] if args.corrected else (args.replace or [])
    if len(set(revised)) != len(revised) or not set(revised) <= set(DESKS[desk]):
        cli.error("Choose each replacement once from " + ", ".join(DESKS[desk]))
    if bool(args.read) != bool(args.registers) or (args.read and revised):
        cli.error("--read and --registers go together without demo substitutions")
    if args.compare and (not args.demo or not revised):
        cli.error("Compare the demo with --corrected or --replace")
    if args.templates and (args.aggregate or args.memo or args.trace is not None or args.warehouse):
        cli.error("Use --templates on its own or with fictional substitutions")
    if args.warehouse and args.warehouse.exists():
        cli.error("The warehouse already exists. Select a new edition path and keep the earlier file.")
    try:
        if args.templates:
            templates(desk, args.templates, revised)
            print("Created four CSV sets and their fictional registers in a new folder.")
            return
        data = read(desk, args.read, args.registers) if args.read else demo(desk, revised)
        result = review(desk, data, aggregate=args.aggregate)
        status = 4 if result["population"] != "CHECKED" else (3 if result["state"] == "HOLD" else 0)
        if args.memo:
            print(memo(result))
            if args.strict and status:
                raise SystemExit(status)
            return
        if result["population"] == "CHECKED":
            if args.trace is not None:
                rows = [item for item in result["trace"] if item["id"] == args.trace]
                if len(rows) != 1:
                    cli.error("Choose a linked record from the full review")
                result["trace"] = rows
            if args.compare:
                result["comparison"] = compare(review(desk, demo(desk)), result)
            if args.warehouse:
                from review_store import store
                baseline = review(desk, demo(desk)) if args.demo and revised else None
                result = store(args.warehouse, result, baseline)
        print(json.dumps(result, sort_keys=True, indent=2))
        if args.strict and status:
            raise SystemExit(status)
    except rt.Hold as issue:
        code = str(issue)
        if code not in {"INDEPENDENT_CONTROL", "CONTROL_SCOPE", "CONTROL_EXPIRED", "POPULATION_MISMATCH"}:
            code = "CHECK_EVIDENCE"
        if args.strict:
            print(json.dumps(dict(state="UNVERIFIED", reason=code, external_actions=0)))
            raise SystemExit(4)
        cli.error(code + ". Reconcile the selected rows and independent register before running the desk.")
    except OSError:
        if args.strict:
            print(json.dumps(dict(state="UNAVAILABLE", reason="CHECK_LOCAL_PATHS", external_actions=0)))
            raise SystemExit(5)
        cli.error("Check access to the selected local folders.")
    except (ValueError, TypeError, KeyError, RecursionError):
        cli.error("Check the column maps and data types against this desk's input contract.")


if __name__ == "__main__":
    main()
