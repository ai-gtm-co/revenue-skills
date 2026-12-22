"""One local, read-only CRM-to-forecast review. All proposed actions stay hypothetical."""
import argparse
from collections import defaultdict
from copy import deepcopy
from datetime import timedelta
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from library import evaluate, plain, rt
from operation_inputs import (
    DELIVER, FORECAST, GRAIN, MIGRATE, MOMENTUM, NAMES, PARITY, QUALITY, ROUTE,
    example, fingerprint, fixture, packets, read_batch, shape, validate,
)

GATES = {
    "stage": [QUALITY, MIGRATE],
    "cutover": [QUALITY, MIGRATE, DELIVER, PARITY],
    "assignments": [QUALITY, MIGRATE, DELIVER, PARITY, ROUTE],
    "pipeline": [MOMENTUM, GRAIN, FORECAST],
}
SEQUENCE = {
    QUALITY: "Repair the source cluster. Verify freshness, ownership and external keys.",
    MIGRATE: "Freeze affected target versions and get a reviewed before-image.",
    DELIVER: "Inspect the first blocked offset and the original delivery key before retry.",
    PARITY: "Compare a fresh destination readback. Preserve the stricter restriction.",
    ROUTE: "Review the uncovered territory, named owner and available response slots.",
    MOMENTUM: "Confirm the dated buyer evidence, next step and expected close.",
    GRAIN: "Reconcile the business-date and knowledge-date intervals against the bookings.",
    FORECAST: "Disclose unknown outcomes and separate quota sensitivity from recorded wins.",
}


def overlay(batch, plan):
    """Allow changes to planning assumptions only. Never alter evidence or consent."""
    data = deepcopy(batch)
    identity = dict(type="string", pattern="^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
    rt.validate(plan, shape(dict(
        schema=dict(type="string", const="planning-overlay/1"),
        slip=dict(type="array", items=identity, uniqueItems=True, maxItems=100),
        stress_bps=dict(type=["integer", "null"], minimum=0, maximum=10000),
        seats=dict(type="array", items=shape(dict(id=identity, slots=dict(type="integer", minimum=0, maximum=32))),
                   maxItems=32),
        enable_rules=dict(type="array", items=identity, uniqueItems=True, maxItems=1000),
        disable_rules=dict(type="array", items=identity, uniqueItems=True, maxItems=1000),
    )))
    enabled, disabled = set(plan["enable_rules"]), set(plan["disable_rules"])
    seats, deals, rules = [rt.index(data["tables"][k]) for k in ("proposal", "deals", "coverage")]
    rt.require(not enabled & disabled and enabled | disabled <= rules.keys(), "UNKNOWN_RULE")
    for k in enabled | disabled:
        rules[k]["proposal"] = k in enabled
    for key, row in rt.index(plan["seats"]).items():
        rt.require(key in seats and row["slots"] >= seats[key]["reserved"], "INVALID_SEAT")
        seats[key]["slots"] = row["slots"]
    settings = data["parameters"][FORECAST]
    if plan["stress_bps"] is not None:
        settings["stress_bps"] = plan["stress_bps"]
    for k in plan["slip"]:
        rt.require(k in deals and deals[k]["close"] <= settings["end"], "INVALID_SLIP")
        deals[k]["close"] = (rt.day(settings["end"]) + timedelta(days=1)).isoformat()
    return validate(data)


def reconcile(t, changes):
    """Bind plans, versions and logical delivery bodies across independently supplied extracts."""
    planned, targets, bodies, prior = (rt.index(t[k]) for k in ("planned", "targets", "bodies", "prior"))
    expected, supplied = set(), defaultdict(set)
    problems = defaultdict(set)
    for change in changes:
        info = change["values"]
        key, plan = info["target"], info["plan"]
        if plan is None:
            problems[key].add("QUARANTINED_SOURCE")
        elif planned.get(key) != plan["proposed"]:
            problems[key].add("PLAN_DRIFT")
        if plan and info["action"] != "KEEP":
            expected.add(key)
    keys = {x["target"] for x in t["links"]}
    for k in keys ^ planned.keys():
        problems[k].add("TARGET_SCOPE")
    for message in t["outbox"]:
        k = message["entity"]
        supplied[k].add(message["key"])
        if (k not in planned or message["operation"] != "upsert"
                or message["version"] != planned[k]["version"]
                or bodies[message["body"]]["digest"] != fingerprint(planned[k])):
            problems[k].add("PAYLOAD_DRIFT")
        if (prior.get(k, {}).get("version") != targets.get(k, {}).get("version")
                or prior.get(k, {}).get("operation", "upsert") != "upsert"):
            problems[k].add("CHECKPOINT_DRIFT")
    for k in supplied.keys() | expected:
        if k in expected and len(supplied[k]) != 1:
            problems[k].add("DELIVERY_COVERAGE")
        if k not in expected and k not in problems:
            problems[k].add("EXTRA_DELIVERY")
    return {k: sorted(v) for k, v in sorted(problems.items())}


def review(batch):
    results = {}
    for key, data in packets(batch):
        result = evaluate("gtm-" + key, data)
        if result["population"] != "CHECKED":
            raise rt.Hold(key + "/" + next(iter(result["issues"])))
        results[key] = result
    links = reconcile(batch["tables"], results[MIGRATE]["records"])
    rt.require(results[GRAIN]["metrics"]["source_minor"] == results[FORECAST]["metrics"]["booked_minor"],
               "BOOKING_DIVERGENCE")
    gates = {}
    for name, dependencies in GATES.items():
        holds = [k for k in dependencies if results[k]["state"] == "HOLD"]
        if links and MIGRATE in dependencies:
            holds.append("crosswalk-to-receipt")
        gates[name] = dict(state="HOLD" if holds else "REVIEW", blockers=holds)
    return dict(schema="operations-review/1", authority="none", external_actions=0,
                state="HOLD" if links or any(r["held"] for r in results.values()) else "REVIEW",
                population="CHECKED", scope=batch["scope"], as_of=batch["as_of"], currency=batch["currency"],
                evidence=fingerprint(batch), gates=gates, binding=links, checks=results)


def summary(report):
    return {**report, "checks": {
        key: {k: v for k, v in r.items() if k in ("state", "owner", "held", "total", "metrics", "issues", "next")}
        for key, r in report["checks"].items()}}


def queue(report):
    tasks = []
    for key, r in report["checks"].items():
        held = [dict(id=x["id"], reasons=x["issues"]) for x in r["records"] if x["issues"]]
        if key == DELIVER:
            held = [x for x in held if "BLOCKED" not in x["reasons"]]
        if held:
            tasks.append(dict(check=key, owner=r["owner"], review=SEQUENCE[key], items=held))
    if report["binding"]:
        tasks.append(dict(check="crosswalk-to-receipt", owner="migration lead",
                          review="Reconcile proposed images, immutable payloads and prior versions.",
                          items=[dict(id=k, reasons=v) for k, v in report["binding"].items()]))
    return dict(state=report["state"], gates=report["gates"], tasks=tasks, authority="none")


def trace(batch, report, target):
    t = batch["tables"]
    linked = {r["id"] for r in t["links"] if r["target"] == target}
    ids = {k: {r["id"] for r in t[k] if r["account"] == target} for k in ("leads", "deals", "wins")}
    delivery = {r["id"] for r in t["outbox"] if r["entity"] == target}
    rt.require(linked or any(ids.values()) or delivery or target in rt.index(t["readback"]), "UNKNOWN_TARGET")
    keys = (linked, linked, delivery, {target}, ids["leads"], ids["deals"], ids["wins"], ids["deals"])
    checks = {name: [x for x in report["checks"][name]["records"] if x["id"] in group]
              for name, group in zip(NAMES, keys, strict=True)}
    return dict(target=target, as_of=batch["as_of"], state=report["state"], gates=report["gates"],
                binding=report["binding"].get(target, []), checks=checks, authority="none")


def compare(first, second):
    rt.require(all(first[k] == second[k] for k in ("scope", "as_of", "currency")), "SCENARIO_SCOPE")
    changes = {}
    for name in NAMES:
        left, right = (r["checks"][name] for r in (first, second))
        before, after = (rt.index(r["records"]) for r in (left, right))
        different = [k for k in sorted(before.keys() | after.keys()) if before.get(k) != after.get(k)]
        metrics = {k: [v, right["metrics"].get(k)] for k, v in left["metrics"].items()
                   if v != right["metrics"].get(k)}
        if different or metrics or left["state"] != right["state"]:
            changes[name] = dict(before=left["state"], after=right["state"], records=different, metrics=metrics)
    return dict(schema="operations-comparison/1", authority="none", as_of=first["as_of"],
                currency=first["currency"], evidence=[first["evidence"], second["evidence"]],
                before=first["gates"], after=second["gates"], differences=changes,
                binding=[first["binding"], second["binding"]])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    source = cli.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="Use the bundled fictional cut")
    source.add_argument("--templates", type=Path, help="Write mapped fictional CSVs into a new folder")
    source.add_argument("--read", type=Path, help="Use mapped CSVs with an independent register")
    cli.add_argument("--register", type=Path, help="Separate steward register for --read")
    cli.add_argument("--repaired", action="store_true", help="Use the corrected fictional cut")
    cli.add_argument("--overlay", type=Path, help="Change only planning assumptions")
    output = cli.add_mutually_exclusive_group()
    output.add_argument("--compare", action="store_true", help="Compare a plan with its base or both demos")
    output.add_argument("--account", help="Trace one destination ID across the checks")
    output.add_argument("--queue", action="store_true", help="Prioritize the owner work list")
    output.add_argument("--detail", choices=NAMES, help="Explain one check at row grain")
    output.add_argument("--warehouse", type=Path, help="Write a new, local SQLite snapshot")
    output.add_argument("--memo", action="store_true", help="Print a short operating brief")
    opt = cli.parse_args()
    if bool(opt.read) != bool(opt.register) or opt.read and opt.repaired:
        cli.error("Pair --read and --register. Use --repaired only with fictional inputs.")
    if opt.compare and not opt.overlay and (not opt.demo or opt.repaired):
        cli.error("Choose --demo --compare or supply --overlay for a scenario comparison")
    try:
        if opt.templates:
            if any((opt.compare, opt.account, opt.queue, opt.detail, opt.overlay, opt.warehouse, opt.memo)):
                cli.error("Choose the template action alone")
            n = fixture(opt.templates, opt.repaired)
            print(f"Created {n} fictional tables, columns.json and an example register.json")
            return
        original = read_batch(opt.read, opt.register) if opt.read else example(opt.repaired)
        batch = (overlay(original, rt.load(plain(opt.overlay))) if opt.overlay
                 else example(True) if opt.compare else original)
        report = review(batch)
        if opt.compare:
            output = compare(review(original), report)
        elif opt.account is not None:
            output = trace(batch, report, opt.account)
        elif opt.queue:
            output = queue(report)
        elif opt.detail:
            output = dict(result=report["checks"][opt.detail], gates=report["gates"], authority="none")
        elif opt.warehouse:
            from operation_store import write_store
            output = write_store(batch, report, opt.warehouse)
        elif opt.memo:
            print(memo(report))
            return
        else:
            output = summary(report)
        print(json.dumps(output, indent=2, allow_nan=False))
    except rt.Hold as exc:
        print(json.dumps(dict(state="HOLD", population="UNVERIFIED", reason=str(exc), authority="none",
                              next="Review data scope and evidence before using any subset.")))
        raise SystemExit(2)
    except (OSError, ValueError, TypeError, KeyError, OverflowError, RecursionError, sqlite3.Error) as exc:
        if type(exc) == ValueError and str(exc).startswith("Review table "):
            cli.error(str(exc))
        cli.error("Review the input shapes, chosen action and local paths. Use a new destination.")


def memo(report):
    metrics = {k: v["metrics"] for k, v in report["checks"].items()}
    route, forecast = metrics[ROUTE], metrics[FORECAST]
    grain, migration = metrics[GRAIN], metrics[MIGRATE]
    first = next((x["review"] for x in queue(report)["tasks"]), "Request independent review before use.")

    def amount(value):
        return f"{value:,}" if value is not None else "withheld"

    return "\n".join([
        f'{report["as_of"]} | {report["state"]} | {report["currency"]} minor units | planning only',
        "  ".join(f'{k} {v["state"]}' for k,v in report["gates"].items()),
        f'Migration   {migration["creates"]} creates, {migration["updates"]} updates, '
        f'{migration["unchanged"]} unchanged. Held value {amount(migration["quarantined_minor"])}.',
        f'Delivery    Last contiguous offset {metrics[DELIVER]["safe_through"]}. '
        f'Gross readback discrepancy {amount(metrics[PARITY]["absolute_gap_minor"])}.',
        f'Assignment  {route["baseline_placed"]} to {route["proposed_placed"]} planned. '
        f'{route["displaced"]} displaced, {route["excluded"]} excluded.',
        f'Pipeline    {amount(metrics[MOMENTUM]["watch_minor"])} needs follow-up. '
        f'Counted once {amount(grain["unique_minor"])} of {amount(grain["source_minor"])} in bookings.',
        f'Forecast    {amount(forecast["downside_minor"])} / {amount(forecast["base_minor"])} / '
        f'{amount(forecast["upside_minor"])} against {amount(forecast["target_minor"])}.',
        f'Next        {first}',
    ])


if __name__ == "__main__":
    main()
