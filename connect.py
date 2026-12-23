"""Run a named local review across trusted sibling checkouts, without service access."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from agent import Parser, Problem, absolute, decode, read, record, write, EXITS

ROUTES = {'correction': ['deal-triage', 'approval-graph', 'delivery-recovery'],
 'inbound': ['lead-routing', 'deal-triage', 'approval-graph'],
 'outbound': ['sales-claim-checker', 'reply-desk', 'delivery-recovery'],
 'pipeline': ['crm-diff', 'weekly-close', 'forecast-backtest'],
 'quality': ['revenue-skills', 'crm-diff', 'weekly-close'],
 'terms': ['deal-desk', 'wait-or-act', 'approval-graph']}
CONTROLS = {"deal-triage": {"at": "2026-12-01T15:01:00Z", "slots": 1},
            "deal-desk": {"at": 7}, "sales-claim-checker": {"at": 28}}
# Each downstream review reads the same bytes as the upstream review.
SHARED = {"deal-triage": {"branch-queue.json": "queue.json"},
          "approval-graph": {k: k for k in ("queue.json", "register.json", "readback.json")},
          "delivery-recovery": {"correction.json": "readback.json"}}


def call(tool, *args):
    script = (ROOT if tool == "revenue-skills" else ROOT.parent / tool) / "agent.py"
    if script.resolve() != script or not script.is_file():
        raise Problem("CHECKOUT", "Place the trusted checkout beside revenue-skills.", tool_required=tool)
    proc = subprocess.run([sys.executable, "-I", "-B", "-S", str(script), *map(str, args)],
                          stdin=subprocess.DEVNULL, capture_output=True, timeout=135, cwd=script.parent)
    data = decode(proc.stdout)
    if (data.get("tool") != tool or data.get("schema") != "revenue-agent/1"
            or data.get("authority") != "none" or data.get("external_actions") != 0
            or data.get("state") not in (*EXITS, "COPIED")
            or proc.returncode != EXITS.get(data["state"], 0)):
        raise Problem("INCOMPATIBLE", "Check the sibling tool edition.", tool_required=tool)
    return data


def init(folder, tools, linked):
    if folder.exists() or folder.resolve() != folder or any(folder.is_relative_to(ROOT.parent / s)
                                                           for s in [*tools, "revenue-skills"]):
        raise Problem("FOLDER", "Choose a new private folder outside the tools.")
    folder.mkdir()
    for tool in (["approval-graph"] if linked else tools):
        result = call(tool, "init", folder / tool)
        if result["state"] != "COPIED":
            raise Problem("INIT", "Check the destination and checkout.", tool_required=tool)
    controls = {s: CONTROLS.get(s, {}) for s in tools}
    write(folder / "controls.json", json.dumps(controls, indent=2).encode(), ".json")
    return record(state="COPIED", fictional=True, steps=tools)


def review(route, folder):
    tools = ROUTES[route]
    linked = route == "correction" and folder
    controls = decode(read(folder / "controls.json")) if folder else {}
    if folder and set(controls) != set(tools):
        raise Problem("CONTROLS", "Use the controls for this route.")
    shared = {}
    if linked:
        shared = {name: read(folder / "approval-graph" / name) for name in SHARED["approval-graph"]}
    results, actions = [], []
    with tempfile.TemporaryDirectory(prefix="review-route-") as tmp:
        for tool in tools:
            if not folder:
                step = call(tool, "example")
            else:
                src = folder / tool
                if linked:
                    src = Path(tmp) / tool
                    src.mkdir()
                    for name, key in SHARED[tool].items():
                        (src / name).write_bytes(shared[key])
                settings = controls[tool]
                if set(settings) != set(CONTROLS.get(tool, {})):
                    raise Problem("CONTROLS", "Check the time and capacity settings.", tool_required=tool)
                flags = [x for k, v in settings.items() for x in ("--" + k, str(v))]
                profile = folder / (tool + ".columns.json")
                if profile.exists():
                    flags.extend(["--map", profile])
                step = call(tool, "run", src, *flags)
            results.append(step)
            actions.append(dict(tool=tool, state=step["state"], owner=step.get("owner"),
                                next=step["next"], reason=step.get("reason")))
            if step["state"] in ("INVALID", "UNVERIFIED"):
                break
    if linked and any(read(folder / "approval-graph" / k) != v for k, v in shared.items()):
        raise Problem("CHANGED", "Review the correction again from a frozen packet.")
    state = next(s for s in ("INVALID", "UNVERIFIED", "HOLD", "REVIEW")
                 if any(x["state"] == s for x in results))
    return record(state=state, route=route, steps=results, pending=tools[len(results):],
                  actions=actions, next=next(row["next"] for row in actions if row["state"] == state))


def main():
    parser = Parser(allow_abbrev=False)
    parser.add_argument("command", choices=["describe", "example", "init", "run"])
    parser.add_argument("route", choices=list(ROUTES), nargs="?")
    parser.add_argument("folder", nargs="?")
    parser.add_argument("--save")
    args = parser.parse_args()
    if args.command == "describe":
        return record(state="DESCRIBED", routes=ROUTES, parameters=CONTROLS)
    if not args.route or bool(args.folder) != (args.command in ("run", "init")):
        raise Problem("ARGUMENTS", "Use example ROUTE or init/run ROUTE FOLDER.")
    folder = absolute(args.folder) if args.folder else None
    if args.command == "init":
        return init(folder, ROUTES[args.route], args.route == "correction")
    output = review(args.route, folder)
    if args.save:
        dest = absolute(args.save)
        if any(dest.is_relative_to(ROOT.parent / s) for s in ROUTES[args.route]):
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
