"""Find a revenue review, try a case, or copy one complete skill into a new folder."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent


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
    if not {"LICENSE", "SKILL.md"}.issubset(result):
        raise ValueError("Incomplete unit.")
    return result


def show(row):
    print(row["id"][4:].ljust(28), row["type"].ljust(10), row["title"])
    print("  " + row["summary"])
    print("  " + row["path"])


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
    if p.returncode:
        raise ValueError("The example stopped. Check the runtime and original files.")
    sample = json.loads(p.stdout)
    if sample != read("checks/" + row["id"] + ".json") or sample.get("authority") != "none":
        raise ValueError("The example differs from the recorded result.")
    print(json.dumps(sample, indent=2, allow_nan=False))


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
    routes = tracks()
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
                "The cross-skill playbook runner and the full export tools stay in the original library. "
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
    args = cli.parse_args()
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
        print(len(catalog()), "skills,", sum(len(unit(r)) for r in catalog()), "checked files")
    elif args.command == "play":
        return subprocess.call([sys.executable, "-I", "-B", "-S", "workflows/play.py", args.playbook,
                                "--practice" if args.practice else "--demo"], cwd=ROOT, timeout=100)
    else:
        row = select(args.id)
        if args.command == "copy":
            export(row, args.to)
        elif args.command == "demo":
            demo(row)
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
