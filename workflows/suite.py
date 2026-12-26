"""Run the applicable local tools for one frozen workspace and retain the native findings."""
import sys
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from local_paths import local_path
from ops_io import ROOT, Stop, decode, digest, private, read, require, write
from workspace import INPUTS, load
from recipes import RECIPES, findings, renewals, write_queue

CLOCKS = {"deal-desk": "deal_at", "sales-claim-checker": "claim_at"}


def register(commands):
    cmd = commands.add_parser("run-all", help="Run matching local tools and save a review folder")
    cmd.add_argument("folder", type=local_path)
    cmd.add_argument("--out", type=local_path, required=True, help="New private results folder")
    cmd.add_argument("--tools-dir", type=local_path, default=ROOT.parent, help="Parent of pinned companion folders")
    cmd.add_argument("--exports", type=local_path, help="Read exact native files from the original export folder")
    select = cmd.add_mutually_exclusive_group()
    select.add_argument("--recipe", choices=sorted(RECIPES), help="Require every review for this workflow.")
    select.add_argument("--only", choices=sorted(INPUTS), action="append", help="Require this tool. Repeat as needed.")
    cmd.add_argument("--deal-at", type=int, help="Current whole minute on the quote clock")
    cmd.add_argument("--claim-at", type=int, help="Review tick on the permission clock")


def binding(folder):
    return digest(read(folder / "manifest.json"))


def read_run(path, folder):
    data = read(path / "run.json")
    require(digest(data) == read(path / "digest.txt").decode().strip(), "Run changed. Repeat the checks.")
    result = decode(data)
    require(result["schema"] == "workspace-run/1" and result["workspace"] == binding(folder),
            "Choose the run for this exact workspace.")
    if "queue_sha256" in result:
        require(digest(read(path / "renewals.csv")) == result["queue_sha256"], "Renewal queue changed.")
    return result


def freeze(args, tool, info, files, dest):
    # Only known packet paths enter the execution folder. Never execute anything from an export.
    hashes = {}
    for name in INPUTS[tool]:
        source = info["sources"].get(name)
        if source and name in ("correction.json", "readback.json"):
            require(Path(source).name == name, "Rebuild the workspace with separate review and recovery packets.")
        if name in info["prepared"]:
            path = args.folder / "inputs" / tool / name
            expected = info.get("prepared_sha256", {}).get(name)
            if not expected and source:
                expected = files[source]["sha256"]
        elif args.exports and source:
            path = args.exports / source
            require(path.resolve().is_relative_to(args.exports), "Check the original export path.")
            expected = files[source]["sha256"]
        else:
            raise Stop("Prepare the reviewed mapping with --prepare or supply native files using --exports.")
        data = read(path)
        require(digest(data) == expected, "Inputs changed or lack a digest. Prepare a fresh cut.")
        target = dest / name
        target.parent.mkdir(exist_ok=True, parents=True, mode=0o700)
        write(target, data)
        hashes[name] = expected
    return hashes


def assess(args, tool, info, files, lock, required):
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    import connect
    import setup_routes
    if info["missing"] or info["ambiguous"]:
        if not required and not (info["sources"] or info["projected"] or info["ambiguous"]):
            return dict(state="NOT_APPLICABLE", next="No matching inputs.")
        return dict(state="UNVERIFIED", next="Resolve missing or ambiguous inputs.",
                    missing=info["missing"], ambiguous=info["ambiguous"])
    flags = []
    if tool in CLOCKS:
        field = CLOCKS[tool]
        clock = getattr(args, field)
        if clock is None or clock < 0:
            return dict(state="UNVERIFIED", next="Supply --" + field.replace("_", "-") + " for this cut.")
        flags = ["--at", str(clock)]
    pin = lock.get(tool)
    if tool != "revenue-skills":
        try:
            setup_routes.verify(args.tools_dir / tool, pin)
            setup_routes.runtime([tool], lock)
        except (OSError, ValueError, subprocess.SubprocessError):
            return dict(state="UNVERIFIED", next="Check the pinned installation and runtime with setup_routes.py.")
    try:
        with TemporaryDirectory(dir=args.out.parent) as tmp:
            packet = Path(tmp) / "packet"
            hashes = freeze(args, tool, info, files, packet)
            mapping = []
            if "mapping_sha256" in info:
                raw = read(args.folder / (tool + ".columns.json"))
                require(digest(raw) == info["mapping_sha256"], "The reviewed packet mapping changed.")
                profile = Path(tmp) / "columns.json"
                write(profile, raw)
                mapping = ["--map", profile]
                hashes["@mapping"] = digest(raw)
            receipt = connect.call(args.tools_dir, tool, None, "run", packet, *flags, *mapping)
            if mapping and receipt["state"] in ("REVIEW", "HOLD"):
                require(receipt.get("mapping_sha256") == info["mapping_sha256"],
                        "The native review used a different mapping.")
            require(receipt["state"] in ("HOLD", "INVALID", "REVIEW", "UNVERIFIED"), "Unexpected result.")
            return dict(state=receipt["state"], owner=receipt.get("owner"), next=receipt.get("next"),
                        reason=receipt.get("reason"), receipt=receipt, inputs=hashes, controls=flags,
                        revision=pin["revision"] if pin else digest(read(ROOT / "agent.py")))
    except Stop as exc:
        return dict(state="UNVERIFIED", next=str(exc))
    except (OSError, ValueError, connect.Problem, subprocess.SubprocessError, KeyError, TypeError):
        return dict(state="UNVERIFIED", next="Check local files, tool version and runtime. No result was accepted.")


def run(args):
    graph = load(args.folder)
    initial = binding(args.folder)
    dest = private(args.out)
    require(dest.parent.is_dir() and not dest.exists() and not dest.is_relative_to(args.folder)
            and (not args.exports or not dest.is_relative_to(args.exports)), "Choose a new sibling results folder.")
    report = decode(read(args.folder / "report.json"))
    lock = decode(read(ROOT / "tools/routes.lock.json"))
    checks = {}
    recipe = getattr(args, "recipe", None)
    queue = None
    for tool in sorted(set(RECIPES.get(recipe, args.only or INPUTS))):
        if tool == "renewal":
            checks[tool], queue = renewals(graph)
        else:
            checks[tool] = assess(args, tool, report["tools"][tool], report["files"], lock, bool(args.only or recipe))
        result = checks[tool]
        facts = (result.get("receipt", {}).get("decision") or {}).get("facts") or {}
        result["metrics"] = findings(tool, facts)
    load(args.folder)
    require(initial == binding(args.folder), "Workspace changed during the review.")
    states = {x["state"] for x in checks.values()}
    state = next((v for v in ("INVALID", "UNVERIFIED", "HOLD") if v in states), "REVIEW")
    if state != "INVALID" and (graph["issues"] or states == {"NOT_APPLICABLE"}):
        state = "UNVERIFIED"
    summary = dict(schema="workspace-run/1", recipe=recipe, state=state, at=graph["at"], workspace=initial,
                   authority="none", external_actions=0, issues=graph["issues"], checks=checks)
    with TemporaryDirectory(dir=dest.parent) as tmp:
        folder = Path(tmp) / "run"
        folder.mkdir(mode=0o700)
        if queue is not None:
            write_queue(folder, queue)
            summary["queue_sha256"] = digest(read(folder / "renewals.csv"))
        write(folder / "run.json", summary)
        write(folder / "digest.txt", (digest(read(folder / "run.json")) + "\n").encode())
        folder.rename(dest)
    return dict(state=state, authority="none", completed=sum("receipt" in v for v in checks.values()),
                checks={k: v["state"] for k, v in checks.items()},
                next="Inspect run.json or pass the results folder to dashboard --run.")
