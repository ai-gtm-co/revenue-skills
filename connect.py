"""Run connected reviews in trusted local checkouts. No live provider access."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from agent import Parser, Problem, absolute, decode, read, record, write, EXITS, LIMIT

ROUTES = {
    "correction": ["deal-triage", "approval-graph", "delivery-recovery"],
    "inbound": ["lead-routing", "approval-graph"],
    "outbound": ["sales-claim-checker", "reply-desk", "delivery-recovery"],
    "pipeline": ["crm-diff", "weekly-close", "forecast-backtest"],
    "quality": ["revenue-skills", "crm-diff", "weekly-close"],
    "terms": ["deal-desk", "approval-graph"],
}
MODULES = {"deal-triage": "lead-routing", "wait-or-act": "deal-desk"}
PAIRED = {"inbound": "lead-routing", "terms": "deal-desk"}
LEGACY = {"inbound": ["lead-routing", "deal-triage", "approval-graph"],
          "terms": ["deal-desk", "wait-or-act", "approval-graph"]}
CONTROLS = {"deal-triage": {"at": "2026-12-01T15:01:00Z", "slots": 1},
            "deal-desk": {"at": 7}, "sales-claim-checker": {"at": 28}}
SHARED = {"deal-triage": {"branch-queue.json": "queue.json"},
          "approval-graph": {k: k for k in ("queue.json", "register.json", "readback.json")},
          "delivery-recovery": {"correction.json": "readback.json"}}


def checkout(base, tool):
    name = MODULES.get(tool, tool)
    if name == "revenue-skills":
        return ROOT
    # Only interpret an explicitly selected parent containing this exact hub as an owner tree.
    if base / "ai-gtm-co/revenue-skills" == ROOT:
        from tools.verify_release import REPOS
        return base / REPOS[name]
    return base / name


def defaults(tool, paired):
    key = "deal-triage" if tool == paired == "lead-routing" else tool
    return CONTROLS.get(key, {})


def call(base, tool, paired, *args):
    script = checkout(base, tool) / "agent.py"
    if script.resolve() != script or not script.is_file():
        raise Problem("CHECKOUT", "Use setup_routes.py for this route.", tool_required=MODULES.get(tool, tool))
    prefix = [tool] if tool in MODULES else ["combined"] if tool == paired else []
    proc = subprocess.run([sys.executable, "-I", "-B", "-S", str(script), *prefix, *map(str, args)],
                          stdin=subprocess.DEVNULL, capture_output=True, timeout=210, cwd=script.parent)
    data = decode(proc.stdout)
    if (data.get("tool") != tool or data.get("schema") != "revenue-agent/1"
            or data.get("authority") != "none" or data.get("external_actions") != 0
            or data.get("state") not in (*EXITS, "COPIED")
            or proc.returncode != EXITS.get(data["state"], 0)):
        raise Problem("INCOMPATIBLE", "Check the installed tool edition.", tool_required=tool)
    return data


def init(base, route, folder, strict=False):
    from route_evidence import pin
    pin(base, ROOT, ROUTES[route], MODULES)
    tools, paired = ROUTES[route], PAIRED.get(route)
    if folder.exists() or folder.resolve() != folder or any(folder.is_relative_to(checkout(base, s))
                                                           for s in [*tools, "revenue-skills"]):
        raise Problem("FOLDER", "Choose a new private folder outside the tools.")
    population = route == "pipeline" and strict
    if population and any((p / ".git").exists() for p in folder.parents):
        raise Problem("FOLDER", "Choose a private folder outside Git.")
    folder.mkdir(mode=0o700)
    for tool in (["approval-graph"] if route == "correction" else tools):
        if population and tool == "weekly-close":
            continue
        extra = ["--strict"] if strict and tool == "deal-desk" else []
        result = call(base, tool, paired, "init", folder / tool, *extra)
        if result["state"] != "COPIED":
            raise Problem("INIT", "Check the destination and checkout.", tool_required=tool)
    controls = {s: defaults(s, paired) for s in tools}
    context = dict(schema="route-scope/1", scope="north",
                   case_id="deal-e9e4bb2e0402636c" if route in ("terms", "inbound", "correction") else route + "-sample",
                   revision="review-1", assignments={})
    if population:
        from close_population import example
        example(folder, controls, context)
    write(folder / "controls.json", json.dumps(controls, indent=2).encode(), ".json")
    write(folder / "context.json", json.dumps(context, indent=2).encode(), ".json")
    return record(state="COPIED", fictional=True, steps=tools, combined=paired)


def sources_for(base, tools, paired):
    sources = {}
    for tool in tools:
        spec = checkout(base, tool)
        if tool in MODULES:
            spec /= tool
        sources[tool] = list(decode(read(spec / "workflow.json"))["inputs"])
    if paired == "lead-routing":
        sources[paired] += ["branch-queue.json", "review-links.csv"]
    if paired == "deal-desk":
        sources[paired].append("policy.json")
    return sources


def review(base, route, folder, reference=None, expect=None, strict=False):
    from route_evidence import digest, make, pin, scope, snapshot
    if folder is None:
        with tempfile.TemporaryDirectory(prefix="route-example-") as tmp:
            demo = Path(tmp) / "packet"
            init(base, route, demo, strict=strict or route == "terms")
            sample = checkout(base, "deal-desk") / "examples/reviewed-offer.json" if route == "terms" else None
            return dict(review(base, route, demo, sample), fictional=True)

    controls = decode(read(folder / "controls.json"))
    legacy = bool(route in LEGACY and set(controls) == set(LEGACY[route]))
    tools = LEGACY[route] if legacy else ROUTES[route]
    paired = None if legacy else PAIRED.get(route)
    if set(controls) != set(tools):
        raise Problem("CONTROLS", "Use the controls for this route.")
    linked = route == "pipeline" and controls["weekly-close"] != {}
    if linked and (not isinstance(controls["weekly-close"], dict) or set(controls["weekly-close"]) != {"population"}):
        raise Problem("CONTROLS", "Supply the reviewed population control for this close.")
    if strict and not linked:
        raise Problem("CONTROLS", "Supply the reviewed population control for this close.")
    versions = pin(base, ROOT, tools, MODULES, linked)
    sources = sources_for(base, tools, paired)

    def capture():
        return snapshot(folder, route, tools, paired, sources, reference)

    try:
        frozen = capture()
    except Problem as error:
        if linked and error.data["reason"] == "INPUT_FILE":
            error.data.update(unknown_exposure=dict(unbounded=True, deals=None))
        raise
    context = scope(frozen, tools)  # Reject invalid reviewer assignments before running any work.
    if decode(frozen["controls.json"]) != controls:
        raise Problem("CHANGED", "The route controls changed. Start again.")
    pins = {name: digest(data) for name, data in frozen.items()}
    if expect:
        prior = decode(read(expect))
        receipt = prior.get("receipt", prior)
        if (receipt.get("schema") != "review-route/2" or receipt.get("route") != route
                or receipt.get("authority") != "none" or receipt.get("external_actions") != 0
                or receipt.get("evidence_sha256") != digest([route, pins, versions])):
            return record(state="UNVERIFIED", reason="STALE_RECEIPT", route=route, steps=[], actions=[], pending=tools,
                          next="Inputs, profile, assignments or versions changed. Review a new cut.")
    results = {}
    with tempfile.TemporaryDirectory(prefix="review-route-") as tmp:
        staging = Path(tmp)
        for name, data in frozen.items():
            path = staging / name
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            path.write_bytes(data)
        for tool in tools:
            src = staging / tool
            if route == "correction":
                src.mkdir(exist_ok=True)
                for name, key in SHARED[tool].items():
                    (src / name).write_bytes(frozen["approval-graph/" + key])
            settings = {} if linked and tool == "weekly-close" else controls[tool]
            if not isinstance(settings, dict) or set(settings) != set(defaults(tool, paired)):
                raise Problem("CONTROLS", "Check time and capacity settings.", tool_required=tool)
            flags = [x for k, v in settings.items() for x in ("--" + k, str(v))]
            profile = staging / (tool + ".columns.json")
            if profile.exists():
                flags.extend(["--map", profile])
            if tool == paired == "deal-desk" and reference:
                flags.extend(["--reference", staging / "@reference"])
            try:
                results[tool] = call(base, tool, paired, "run", src, *flags)
            except Problem as problem:
                results[tool] = {**problem.data, "tool": tool, "schema": "revenue-agent/1",
                                 "authority": "none", "external_actions": 0}
        if linked:
            from close_population import reconcile
            reconcile(staging, frozen, results, context, checkout(base, "crm-diff"), checkout(base, "weekly-close"))
    if frozen != capture() or versions != pin(base, ROOT, tools, MODULES, linked):
        return record(state="UNVERIFIED", reason="INPUT_CHANGED", route=route, steps=[], actions=[], pending=tools,
                      next="The packet changed during review. Freeze the complete route again.")
    receipt = make(route, frozen, paired, versions, results)
    actions = receipt["steps"]
    states = {s["state"] for s in actions}
    if receipt["relationship"]["state"] == "UNVERIFIED":
        states.add("UNVERIFIED")
    state = next(s for s in ("INVALID", "UNVERIFIED", "HOLD", "REVIEW") if s in states)
    message = next((a["next"] for a in actions if a["state"] == state), "Check scope and relationship evidence.")
    reason = None
    if receipt["relationship"]["state"] == "UNVERIFIED":
        reason = "RELATIONSHIP_UNVERIFIED"
        message = "Check packet identity, the independent reference and every held step. No joint approval."
    receipt.update(state=state, stable=True)
    if expect and digest(prior.get("receipt", prior)) != digest(receipt):
        return record(state="UNVERIFIED", reason="RECEIPT_MISMATCH", route=route, steps=[], actions=[], pending=tools,
                      next="The saved decision differs from this replay. Review a new cut.")
    return record(state=state, route=route, steps=list(results.values()), pending=[],
                  actions=actions, combined=paired, legacy_independent=legacy, receipt=receipt,
                  reason=reason, next=message)


def arguments():
    parser = Parser(allow_abbrev=False)
    parser.add_argument("command", choices=["describe", "example", "init", "run", "compare", "mapping"])
    parser.add_argument("route", choices=list(ROUTES), nargs="?")
    parser.add_argument("folder", nargs="?")
    parser.add_argument("--save")
    parser.add_argument("--expect", help="A prior review-route/2 result. Refuse any change to the frozen inputs.")
    parser.add_argument("--strict", action="store_true", help="Create a scoped offer or check a pipeline population.")
    parser.add_argument("--reference", help="Independently reviewed offer reference outside the packet.")
    parser.add_argument("--tools-dir", help="Parent of trusted installed sources")
    comparison = parser.add_argument_group("compare two review-route/2 receipts against their original packets")
    for side in ("before", "after"):
        comparison.add_argument("--" + side, nargs=2, metavar=("RECEIPT", "PACKET"), type=absolute)
        comparison.add_argument("--" + side + "-reference", metavar="FILE", type=absolute,
                                help="Separate offer register for this terms packet.")
    comparison.add_argument("--brief", action="store_true", help="Print the comparison for an operator.")
    return parser.parse_args()


def main(args=None):
    if args is None:
        args = arguments()
    base = absolute(args.tools_dir) if args.tools_dir else ROOT.parent
    if args.command == "compare":
        from route_compare import compare
        if (not args.before or not args.after or args.route or args.folder or args.strict
                or args.save is not None or args.expect is not None or args.reference is not None):
            raise Problem("ARGUMENTS", "Use compare --before RECEIPT PACKET --after RECEIPT PACKET.")
        return compare(base, args.before, args.after, args.before_reference, args.after_reference)
    if args.before or args.after or args.before_reference or args.after_reference or args.brief:
        raise Problem("ARGUMENTS", "Use the comparison options only with compare.")
    if args.command == "describe":
        return record(state="DESCRIBED", routes=ROUTES, modules=MODULES, paired=PAIRED,
                      parameters=CONTROLS, route_parameters={
                          route: {s: defaults(s, PAIRED.get(route)) for s in tools}
                          for route, tools in ROUTES.items()})
    if args.command == "mapping":
        if (args.route != "pipeline" or not args.folder or args.strict or args.reference or args.expect or args.save):
            raise Problem("ARGUMENTS", "Use mapping pipeline FOLDER to inspect proposed digests.")
        from close_population import proposed_mapping
        from route_history import location
        return record(state="PROPOSED", approved=False, mapping=proposed_mapping(location(args.folder)),
                      next="Check column meanings, units, aliases, stages and crosswalk against independent records.")
    if not args.route or bool(args.folder) != (args.command in ("run", "init")):
        raise Problem("ARGUMENTS", "Use example ROUTE or init/run ROUTE FOLDER.")
    folder = absolute(args.folder) if args.folder else None
    if ((args.strict and (args.command, args.route) != ("init", "terms") and args.route != "pipeline")
            or (args.reference and (args.command, args.route) != ("run", "terms"))
            or (args.expect and args.command != "run")):
        raise Problem("ARGUMENTS", "Use --strict with init terms or pipeline, --reference with run terms or --expect with run.")
    if args.command == "init":
        return init(base, args.route, folder, strict=args.strict)
    output = review(base, args.route, folder, absolute(args.reference) if args.reference else None,
                    absolute(args.expect) if args.expect else None, strict=args.strict)
    if args.save:
        dest = absolute(args.save)
        if any(dest.is_relative_to(checkout(base, s)) for s in ROUTES[args.route]):
            raise Problem("OUTPUT_PATH", "Save outside the tool checkouts.")
        population = args.route == "pipeline" and (args.strict or any(
            "population" in step for step in output.get("steps", [])))
        if population and folder and dest.is_relative_to(folder):
            raise Problem("OUTPUT_PATH", "Keep the close receipt outside the original packet.")
        data = (json.dumps(output, indent=2) + "\n").encode()
        if population and len(data) > LIMIT:
            raise Problem("SIZE", "Use a smaller complete scope so history can replay the saved review.")
        write(dest, data, ".json")
    return output


if __name__ == "__main__":
    args = None
    try:
        args = arguments()
        response = main(args)
    except Problem as error:
        if error.data["reason"] in ("INPUT_FILE", "PIN_DRIFT", "CHANGED", "REFERENCE_PATH"):
            error.data["state"] = "UNVERIFIED"
        response = record(**error.data)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError, subprocess.SubprocessError):
        response = record(state="INVALID", reason="PACKET", next="Check the input packet and local runtimes.")
    if args and args.command == "compare" and args.brief:
        from route_compare import brief
        print("\n".join(brief(response)))
    else:
        print(json.dumps(response))
    raise SystemExit(EXITS.get(response["state"], 0))
