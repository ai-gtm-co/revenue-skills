"""Run connected reviews in trusted local checkouts. No live provider access."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from agent import Parser, Problem, absolute, decode, read, record, write, EXITS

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
    return ROOT if tool == "revenue-skills" else base / MODULES.get(tool, tool)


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


def init(base, route, folder):
    tools, paired = ROUTES[route], PAIRED.get(route)
    if folder.exists() or folder.resolve() != folder or any(folder.is_relative_to(checkout(base, s))
                                                           for s in [*tools, "revenue-skills"]):
        raise Problem("FOLDER", "Choose a new private folder outside the tools.")
    folder.mkdir()
    for tool in (["approval-graph"] if route == "correction" else tools):
        result = call(base, tool, paired, "init", folder / tool)
        if result["state"] != "COPIED":
            raise Problem("INIT", "Check the destination and checkout.", tool_required=tool)
    controls = {s: defaults(s, paired) for s in tools}
    write(folder / "controls.json", json.dumps(controls, indent=2).encode(), ".json")
    return record(state="COPIED", fictional=True, steps=tools, combined=paired)


def review(base, route, folder):
    controls = decode(read(folder / "controls.json")) if folder else {}
    legacy = bool(folder and route in LEGACY and set(controls) == set(LEGACY[route]))
    tools = LEGACY[route] if legacy else ROUTES[route]
    paired = None if legacy else PAIRED.get(route)
    if folder and set(controls) != set(tools):
        raise Problem("CONTROLS", "Use the controls for this route.")
    frozen = {}
    if route == "correction" and folder:
        frozen = {folder / "approval-graph" / name: read(folder / "approval-graph" / name)
                  for name in SHARED["approval-graph"]}
    if route == "inbound" and folder and not legacy:
        paths = [folder / "lead-routing/branch-queue.json", folder / "approval-graph/queue.json"]
        frozen = {path: read(path) for path in paths}
        if frozen[paths[0]] != frozen[paths[1]]:
            raise Problem("QUEUE_MISMATCH", "Supply the same approved queue export to both steps.")
    results, actions = [], []
    with tempfile.TemporaryDirectory(prefix="review-route-") as tmp:
        for tool in tools:
            if not folder:
                step = call(base, tool, paired, "example")
            else:
                src = folder / tool
                if route == "correction":
                    src = Path(tmp) / tool
                    src.mkdir()
                    for name, key in SHARED[tool].items():
                        (src / name).write_bytes(frozen[folder / "approval-graph" / key])
                settings = controls[tool]
                if not isinstance(settings, dict) or set(settings) != set(defaults(tool, paired)):
                    raise Problem("CONTROLS", "Check the time and capacity settings.", tool_required=tool)
                flags = [x for k, v in settings.items() for x in ("--" + k, str(v))]
                profile = folder / (tool + ".columns.json")
                if profile.exists():
                    flags.extend(["--map", profile])
                step = call(base, tool, paired, "run", src, *flags)
            results.append(step)
            actions.append(dict(tool=tool, state=step["state"], owner=step.get("owner"),
                                next=step["next"], reason=step.get("reason")))
            if step["state"] in ("INVALID", "UNVERIFIED"):
                break
    if any(read(path) != value for path, value in frozen.items()):
        raise Problem("CHANGED", "Repeat the review from a frozen packet.")
    state = next(s for s in ("INVALID", "UNVERIFIED", "HOLD", "REVIEW")
                 if any(x["state"] == s for x in results))
    return record(state=state, route=route, steps=results, pending=tools[len(results):],
                  actions=actions, combined=paired, legacy_independent=legacy,
                  next=next(row["next"] for row in actions if row["state"] == state))


def main():
    parser = Parser(allow_abbrev=False)
    parser.add_argument("command", choices=["describe", "example", "init", "run"])
    parser.add_argument("route", choices=list(ROUTES), nargs="?")
    parser.add_argument("folder", nargs="?")
    parser.add_argument("--save")
    parser.add_argument("--tools-dir", help="Parent of trusted installed sources")
    args = parser.parse_args()
    if args.command == "describe":
        return record(state="DESCRIBED", routes=ROUTES, modules=MODULES, paired=PAIRED,
                      parameters=CONTROLS, route_parameters={
                          route: {s: defaults(s, PAIRED.get(route)) for s in tools}
                          for route, tools in ROUTES.items()})
    if not args.route or bool(args.folder) != (args.command in ("run", "init")):
        raise Problem("ARGUMENTS", "Use example ROUTE or init/run ROUTE FOLDER.")
    base = absolute(args.tools_dir) if args.tools_dir else ROOT.parent
    folder = absolute(args.folder) if args.folder else None
    if args.command == "init":
        return init(base, args.route, folder)
    output = review(base, args.route, folder)
    if args.save:
        dest = absolute(args.save)
        if any(dest.is_relative_to(checkout(base, s)) for s in ROUTES[args.route]):
            raise Problem("OUTPUT_PATH", "Save outside the tool checkouts.")
        write(dest, (json.dumps(output, indent=2) + "\n").encode(), ".json")
    return output


if __name__ == "__main__":
    try:
        response = main()
    except Problem as error:
        response = record(**error.data)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError, subprocess.SubprocessError):
        response = record(state="INVALID", reason="PACKET", next="Check the input packet and local runtimes.")
    print(json.dumps(response))
    raise SystemExit(EXITS.get(response["state"], 0))
