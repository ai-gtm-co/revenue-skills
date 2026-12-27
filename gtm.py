"""Find a revenue review, try a case, or copy one complete skill into a new folder."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent
MARKETING = {"gtm-campaign-attribution", "gtm-creative-clearance"}


def get(path):
    src = ROOT / path
    if src.resolve() != src or not src.is_file() or not src.is_relative_to(ROOT):
        raise ValueError("Use regular files from the extracted edition.")
    return src.read_bytes()


def read(path):
    return json.loads(get(path))


def catalog():
    rows = read("catalog.json")["entries"]
    if len(rows) != 121 or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Incomplete catalog.")
    if any(not re.fullmatch(r"gtm-[a-z0-9-]+", r["id"]) for r in rows):
        raise ValueError("Unexpected skill ID.")
    return rows


def select(key):
    name = key if key.startswith("gtm-") else "gtm-" + key
    for r in catalog():
        if r["id"] == name:
            return r
    raise ValueError("Unknown skill. Try find with part of the name.")


def unit(row):
    name = row["id"]
    prefix = "skills/" + name + "/"
    files = read("checks/materials.json")["units"][name]["files"]
    result = {}
    for file, wanted in files.items():
        if not file.startswith(prefix):
            continue
        path = file[len(prefix):]
        if any(x in ("", ".", "..") for x in path.split("/")) or not re.fullmatch(r"[A-Za-z0-9_.\-/]+", path):
            raise ValueError("Unexpected package path.")
        b = get(file)
        if hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest() != wanted:
            raise ValueError("The local copy differs from the selected edition. Use a fresh reviewed copy.")
        result[path] = b
    required = {"LICENSE", "SKILL.md", "references/brief.md" if row["engine"] == "manual" else "scripts/agent.py"}
    if not required.issubset(result):
        raise ValueError("Incomplete unit.")
    return result


def show(row):
    print(row["id"][4:].ljust(28), row["type"].ljust(10), row["title"])
    print("  " + row["summary"])
    print("  " + row["path"])
    print("  " + row["prompt"])


def export(row, dst):
    files = unit(row)
    dst = Path(os.path.abspath(dst))
    if (dst.exists() or dst.is_symlink() or not dst.parent.is_dir() or dst.resolve() != dst
            or dst.is_relative_to(ROOT)):
        raise ValueError("Use a new folder outside this checkout with an existing parent.")
    dst.mkdir()
    for rel, content in sorted(files.items()):
        path = dst / rel
        if path.resolve() != path or not path.is_relative_to(dst):
            raise ValueError("Unexpected output path.")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(content)
    print(row["id"], len(files), "reviewed files copied. The original folder was unchanged.")


def demo(row):
    unit(row)
    if row["engine"] == "manual":
        print(get(row["path"]).decode("utf8"))
        return
    base = ROOT / "skills" / row["id"]
    argv = ([sys.executable, "-I", "-B", "-S", "scripts/run.py", "--demo"] if row["engine"] == "python"
            else ["node", "scripts/run.mjs", "--demo"])
    p = subprocess.run(argv, cwd=base, capture_output=True, stdin=subprocess.DEVNULL, timeout=60)
    expected = read("checks/" + row["id"] + ".json")
    expected_code = ({"HOLD": 3, "REVIEW": 0}[expected["result"]["state"]] if row["id"] in MARKETING else 0)
    if p.returncode != expected_code:
        raise ValueError("The example stopped. Check the runtime and original files.")
    sample = json.loads(p.stdout)
    if sample != expected or sample.get("authority") != "none":
        raise ValueError("The example differs from the recorded result.")
    print(json.dumps(sample, indent=2, allow_nan=False))
    return p.returncode


def tracks():
    """Resolve each team's questions against the same catalog used by find, show and demo."""
    routes = read("workflows/teams.json")
    plans = {p["id"]: p for p in read("workflows/plays.json")}
    library = {row["id"]: row for row in catalog()}
    assigned = []
    for team, route in routes.items():
        if not re.fullmatch("[a-z-]+", team) or not route["playbooks"]:
            raise ValueError("Invalid team definition.")
        ordered = []
        for key in route["playbooks"]:
            plan = plans[key]
            for step in plan["steps"]:
                row = library[step["skill"]]
                if row["play"] != key or row["engine"] == "manual":
                    raise ValueError("Unexpected playbook entry.")
                ordered.append(row)
        for key in route["procedures"]:
            row = library[key]
            if row["engine"] != "manual":
                raise ValueError("Expected a human procedure.")
            ordered.append(row)
        route["skills"] = ordered
        assigned.extend(x["id"] for x in ordered)
    if sorted(library) != sorted(assigned):
        raise ValueError("The team packs do not partition the catalog.")
    return routes


def pack(team, to):
    from roles import selections
    routes = tracks()
    roles = selections(read("workflows/roles.json"), routes)
    routes.update(roles)
    if team is None:
        if to:
            raise ValueError("Choose a team before copying.")
        for key, route in routes.items():
            print(key.ljust(14), str(len(route["skills"])).rjust(2), "skills   ", route["title"])
            print(" " * 28 + route["question"])
        print("\nPreview a pack with python -I -B -S gtm.py pack migration")
        return
    if team not in routes:
        raise ValueError("Unknown team. Use pack to list the available teams.")
    route = routes[team]
    rows = route["skills"]
    print(route["title"], "/", len(rows), "skills")
    print(route["question"])
    print("Before you begin:", route["evidence"])
    print("Stop when:", route["stop"])
    for row in rows:
        print(" ", row["id"].ljust(34), row["engine"].ljust(8), row["title"])
    if not to:
        return

    # Read and check every included unit before opening an output file.
    dest = Path(os.path.abspath(to))
    if (dest.exists() or dest.is_symlink() or not dest.parent.is_dir() or dest.resolve() != dest
            or dest.is_relative_to(ROOT)):
        raise ValueError("Choose a new folder outside the library with an existing parent.")
    prepared = {}
    details = ["# " + route["title"], "", route["question"], "", route["evidence"], "", route["stop"], "",
               "## Work through a question", "",
               "Open the guide in each folder. The commands below start at the root of this pack. "
               "The examples run locally. Each answer still needs a reviewer.", ""]
    manifest = {"schema": "revenue-pack/1", "team": team, "version": read("catalog.json")["version"],
                "authority": "none", "external_actions": 0, "skills": []}
    for row in rows:
        key, engine = row["id"], row["engine"]
        payload = unit(row)
        prepared.update({key + "/" + name: content for name, content in payload.items()})
        details += ["### [" + row["title"] + "](" + key + "/SKILL.md)", "", row["summary"], "",
                    "**Input** · " + row["input"], ""]
        check = "checks/" + key + ".json"
        if engine == "manual":
            details += ["Review this procedure with a person. There is no automatic score.", ""]
            argv = []
        else:
            prepared[check] = get(check)
            argv = (["python", "-I", "-B", "-S", key + "/scripts/run.py", "--demo"] if engine == "python"
                    else ["node", key + "/scripts/run.mjs", "--demo"])
            details += ["~~~sh", " ".join(argv), "~~~", "", "[Recorded fictional output](" + check + ")", ""]
        manifest["skills"].append({"id": key, "engine": engine, "guide": key + "/SKILL.md", "example": argv,
                                   "expected": check if argv else None})
    details += ["## Using this pack", "",
                "Python examples use Python 3.12. JavaScript examples use Node.js 22.18. No packages are required. "
                "Each typed skill includes a CSV reader. Cross-skill playbooks stay in the full library. "
                "Follow each guide's standalone instructions when working from a copied folder.", "",
                "Keep private inputs and outputs outside this pack. Never act on a demonstration result.", "",
                "[Terms](LICENSE) · [Safe use](SECURITY.md) · [File inventory](pack.json)"]
    prepared["README.md"] = ("\n".join(details) + "\n").encode()
    prepared["LICENSE"] = get("LICENSE")
    prepared["SECURITY.md"] = get("SECURITY.md")
    manifest["sha256"] = {p: hashlib.sha256(v).hexdigest() for p, v in sorted(prepared.items())}
    dest.mkdir(mode=0o700)
    for relative, content in sorted(prepared.items()):
        path = dest / relative
        path.parent.mkdir(exist_ok=True, parents=True)
        if path.resolve() != path or not path.is_relative_to(dest):
            raise ValueError("Unexpected output path.")
        with path.open("xb") as output:
            output.write(content)
    # A completed pack always ends with the inventory. Discard an interrupted copy.
    with (dest / "pack.json").open("xb") as output:
        output.write((json.dumps(manifest, indent=2) + "\n").encode())
    print("Pack complete. Start with README.md in the new folder.")


def agent(row, args):
    """Run a verified local entry point or display a human procedure."""
    unit(row)
    if row["engine"] == "manual":
        if args:
            raise ValueError("This is a human procedure. Use the skill name alone.")
        print(get(row["path"]).decode("utf8"))
        print(get("skills/" + row["id"] + "/references/brief.md").decode("utf8"))
        return 0
    entry = ROOT / "skills" / row["id"] / "scripts/agent.py"
    # The parent working directory defines the caller's relative input paths.
    return subprocess.call([sys.executable, "-I", "-B", "-S", entry, *args],
                           stdin=subprocess.DEVNULL, timeout=100)


def bundle_bytes(name, files):
    """Include only the verified folder. Never walk a directory of the operator's files."""
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for rel, blob in sorted(files.items()):
            member = zipfile.ZipInfo(name + "/" + rel)
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            archive.writestr(member, blob, compress_type=zipfile.ZIP_DEFLATED)
    return data.getvalue()


def matching_folder(path, files):
    if not path.is_dir():
        return False
    found = set()
    for entry in path.rglob("*"):
        if entry.is_symlink() or entry.resolve() != entry:
            return False
        if entry.is_file():
            rel = entry.relative_to(path).as_posix()
            if rel not in files or entry.stat().st_size != len(files[rel]) or entry.read_bytes() != files[rel]:
                return False
            found.add(rel)
    return found == files.keys()


def install(args):
    """Install complete, correctly named skills in an explicit destination without replacement."""
    import roles
    if args.role:
        rows = roles.selections(read("workflows/roles.json"), tracks())[args.role]["skills"]
    elif args.all:
        rows = catalog()
    elif args.team:
        rows = tracks()[args.team]["skills"]
    else:
        rows = [select(name) for name in args.names]
    if not rows or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Choose one or more distinct skills, --team or --all.")
    dest = Path(os.path.abspath(args.to))
    if (str(args.to).startswith(("//", chr(92) * 2)) or args.to.resolve() != dest or dest.resolve() != dest
            or dest.is_relative_to(ROOT) or not dest.parent.is_dir() or dest.is_symlink()
            or (dest.exists() and not dest.is_dir())):
        raise ValueError("Choose a private skills folder outside the library with an existing parent.")
    if args.update or args.remove:
        if not args.role or args.zip:
            raise ValueError("Update and removal are available for managed role folders only.")
    if args.role and not args.zip:
        mode = "remove" if args.remove else "update" if args.update else "install"
        units = {row["id"]: unit(row) for row in rows}
        print(json.dumps(roles.manage(dest, args.role, units, read("catalog.json")["version"], mode, args.dry_run),
                         indent=2))
        return
    ready, unchanged = {}, []
    # Inspect the complete selection before creating the first directory.
    for row in rows:
        name = row["id"]
        files = unit(row)
        item = name + ".zip" if args.zip else name
        path = dest / item
        if path.is_symlink() or path.resolve() != path:
            raise ValueError("Choose a local destination without links.")
        content = bundle_bytes(name, files) if args.zip else files
        if path.exists():
            matches = (path.is_file() and path.stat().st_size == len(content) and path.read_bytes() == content
                       if args.zip else matching_folder(path, files))
            if not matches:
                raise ValueError("Existing " + item + " differs. Keep that copy and choose a fresh destination.")
            unchanged.append(item)
        else:
            ready[item] = content
    if not args.dry_run:
        if not dest.exists():
            dest.mkdir(mode=0o700)
        for name, files in ready.items():
            path = dest / name
            if path.resolve() != path:
                raise ValueError("Unexpected output path.")
            if args.zip:
                with path.open("xb") as handle:
                    handle.write(files)
                continue
            path.mkdir(mode=0o700)
            # Discovery happens on SKILL.md. Write it after all its supporting material.
            for rel in sorted(files, key=lambda r: (r == "SKILL.md", r)):
                out = path / rel
                if out.resolve() != out or not out.is_relative_to(path):
                    raise ValueError("Unexpected output path.")
                out.parent.mkdir(parents=True, exist_ok=True)
                with out.open("xb") as handle:
                    handle.write(files[rel])
    print(json.dumps({"would_install" if args.dry_run else "installed": list(ready),
                      "unchanged": unchanged, "external_actions": 0}, indent=2))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    search = commands.add_parser("find", help="Search the complete catalog by term or playbook")
    search.add_argument("words", nargs="*")
    for name in ("demo", "show", "copy"):
        sub = commands.add_parser(name)
        sub.add_argument("id")
        if name == "copy":
            sub.add_argument("--to", type=Path, required=True, help="New private folder outside the library")
    tasks = commands.add_parser("play", help="Run a fictional multi-step review or its practice alternative")
    tasks.add_argument("playbook", choices=[r["id"] for r in read("workflows/plays.json")])
    tasks.add_argument("--practice", action="store_true")
    commands.add_parser("check", help="Check the files in all 121 folders against the reviewed list")
    packs = commands.add_parser("pack", help="List, preview or copy the standalone skills for one team")
    packs.add_argument("team", nargs="?")
    packs.add_argument("--to", type=Path, help="New private folder outside the library")
    run = commands.add_parser("agent", help="Return an operator brief or a human review procedure")
    run.add_argument("id")
    run.add_argument("arguments", nargs=argparse.REMAINDER, help="Pass through to the standalone agent entry")
    add = commands.add_parser("install", help="Copy complete skill folders into an explicit skills directory")
    add.add_argument("names", nargs="*", help="One or more names from the catalog")
    pick = add.add_mutually_exclusive_group()
    pick.add_argument("--team", choices=sorted(read("workflows/teams.json")))
    roles = read("workflows/roles.json")
    pick.add_argument("--role", choices=sorted(roles), help="Install a small managed role.")
    action = add.add_mutually_exclusive_group()
    action.add_argument("--update", action="store_true", help="Update a pristine managed role.")
    action.add_argument("--remove", action="store_true", help="Remove a pristine managed role.")
    suggestion = commands.add_parser("suggest", help="Match a question to focused roles without running any skill.")
    suggestion.add_argument("question")
    suggestion.add_argument("--role", choices=sorted(roles))
    pick.add_argument("--all", action="store_true", help="Include all 121 folders")
    add.add_argument("--to", type=Path, required=True, help="Local skills directory outside the repository")
    add.add_argument("--zip", action="store_true", help="Create one portable ZIP per selected skill")
    add.add_argument("--dry-run", action="store_true", help="Check the selection and conflicts without writing")
    sys.path.insert(0, str(ROOT / "workflows"))
    import workspace
    workspace.register(commands)
    import decision_desk
    decision_desk.register(commands)
    import suite
    suite.register(commands)
    import decisions
    decisions.register(commands)
    import audience
    audience.register(commands)
    args = cli.parse_args()
    if args.command in ("workspace", "morning", "context", "impact", "dashboard", "proposals", "run-all", "decisions", "report"):
        return workspace.dispatch(args)
    if args.command == "agent":
        return agent(select(args.id), args.arguments)
    if args.command == "suggest":
        from roles import selections, suggest
        selections(roles, tracks())
        print(json.dumps(suggest(roles, args.question, args.role), indent=2))
        return 0
    if args.command == "install":
        if args.names and (args.role or args.team or args.all):
            raise ValueError("Use names, --role, --team or --all separately.")
        install(args)
        return 0
    if args.command == "pack":
        pack(args.team, args.to)
        return 0
    if args.command == "find":
        matches = [r for r in catalog() if all(word.lower() in " ".join(r.values()).lower() for word in args.words)]
        for r in matches:
            show(r)
        print(len(matches), "matches out of 121")
        return 0 if matches else 1
    if args.command == "check":
        from roles import selections
        selections(roles, tracks())
        for name, expected in read("checks/materials.json")["common"].items():
            if hashlib.sha256(get(name).replace(b"\r\n", b"\n")).hexdigest() != expected:
                raise ValueError("The common files differ from the inventory.")
        files = 0
        for row in catalog():
            contents = unit(row)
            files += len(contents)
            if row["mode"] != "procedure":
                mode = "marketing" if row["id"] in MARKETING else row["mode"]
                canonical = get("tools/agent_" + mode + ".py")
                if contents["scripts/agent.py"].replace(b"\r\n", b"\n") != canonical.replace(b"\r\n", b"\n"):
                    raise ValueError("A standalone agent entry differs from its source.")
        print(len(catalog()), "skills,", files, "checked files")
    elif args.command == "play":
        return subprocess.call([sys.executable, "-I", "-B", "-S", "workflows/play.py", args.playbook,
                                "--practice" if args.practice else "--demo"], cwd=ROOT, timeout=100)
    else:
        row = select(args.id)
        if args.command == "copy":
            export(row, args.to)
        elif args.command == "demo":
            return demo(row)
        else:
            show(row)
            print(get(row["path"]).decode("utf8"))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyError, OSError, TypeError, ValueError, subprocess.SubprocessError) as exc:
        print("Could not complete the local review.", str(exc) if isinstance(exc, ValueError)
              else "Check the runtime, catalog and destination.", file=sys.stderr)
        sys.exit(2)
