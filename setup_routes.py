"""Prepare pinned workflow sources in new sibling folders. No package manager required."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from connect import ROUTES, MODULES, checkout

LIMIT = 32 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def runtime(tools, lock):
    require(sys.version_info >= (3, 12), "Use Python 3.12 or newer.")
    if any(lock[s]["node"] for s in tools):
        os.environ["NoDefaultCurrentDirectoryInExePath"] = "1"
        node = shutil.which("node")
        require(node, "This route requires Node.js 22.18 or newer on PATH.")
        version = subprocess.run([node, "--version"], capture_output=True, text=True,
                                 timeout=10, check=True).stdout.strip()
        match = re.fullmatch(r"v(\d+)\.(\d+)\.\d+", version)
        require(match and tuple(map(int, match.groups())) >= (22, 18), "Use Node.js 22.18 or newer.")


def verify(folder, pin):
    digest = hashlib.sha256()
    count = 0
    require(folder.is_dir() and folder.resolve() == folder, "Choose a regular checkout.")
    for path in sorted(folder.rglob("*"), key=lambda f: f.relative_to(folder).as_posix()):
        if path.relative_to(folder).parts[0] == ".git":
            continue
        require(path.resolve() == path, "Linked path in checkout.")
        if path.is_dir():
            continue
        require(path.is_file() and path.stat().st_size <= LIMIT, "Unexpected local file.")
        name = path.relative_to(folder).as_posix()
        digest.update(name.encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest())
        count += 1
    require(count == pin["files"] and digest.hexdigest() == pin["sha256"],
            "The folder differs from the pinned source. Keep it intact and use a fresh parent.")


def fetch(dest, pin):
    repo, rev = pin["repository"], pin["revision"]
    require(re.fullmatch(r"[a-zA-Z0-9-]+/" + re.escape(dest.name), repo)
            and re.fullmatch("[0-9a-f]{40}", rev), "Invalid source pin.")
    url = f"https://codeload.github.com/{repo}/zip/{rev}"
    with urllib.request.urlopen(url, timeout=35) as response:
        data = response.read(LIMIT + 1)
    require(len(data) <= LIMIT, "Source archive exceeds size limit.")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / dest.name
        stage.mkdir()
        with zipfile.ZipFile(io.BytesIO(data)) as src:
            require(sum(x.file_size for x in src.infolist()) <= LIMIT, "Unexpected source size.")
            for entry in src.infolist():
                if entry.is_dir():
                    continue
                prefix, _, name = entry.filename.partition("/")
                require(prefix == dest.name + "-" + rev and name and "\\" not in name and ":" not in name
                        and all(p not in ("", ".", "..", ".git") for p in name.split("/")),
                        "Unexpected archive path.")
                path = stage / name
                require(path.resolve() == path and path.is_relative_to(stage), "Unexpected destination.")
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as out:
                    out.write(src.read(entry))
        verify(stage, pin)
        require(not dest.exists() and not dest.is_symlink(), "Destination appeared during setup.")
        dest.mkdir()
        for path in stage.iterdir():
            path.rename(dest / path.name)


def setup():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("route", choices=["all", *ROUTES])
    parser.add_argument("--check", action="store_true", help="Check local files and runtimes without downloads")
    parser.add_argument("--tools-dir", help="Install into a separate, trusted folder")
    args = parser.parse_args()
    base = Path(os.path.abspath(args.tools_dir)) if args.tools_dir else ROOT.parent
    require(base.resolve() == base and not base.is_relative_to(ROOT), "Choose a folder outside Revenue Skills.")
    lock = json.loads((ROOT / "tools/routes.lock.json").read_bytes())
    tools = sorted({MODULES.get(s, s) for key, names in ROUTES.items() if args.route in ("all", key)
                    for s in names if s != "revenue-skills"})
    runtime(tools, lock)
    require(args.check or base / "ai-gtm-co/revenue-skills" != ROOT,
            "Owner directories are check-only. Install missing tools into a fresh flat parent.")
    if not args.check and not base.exists():
        base.mkdir()
    missing = []
    for tool in tools:
        folder = checkout(base, tool)
        require(not folder.is_symlink(), "Linked destination for " + tool)
        if folder.exists():
            try:
                verify(folder, lock[tool])
            except ValueError as error:
                raise ValueError(f"{tool}. {error}") from error
        else:
            missing.append(tool)
    if args.check and missing:
        raise ValueError("Missing checkouts. " + ", ".join(missing))
    for tool in missing:
        print("Preparing", tool, file=sys.stderr)
        fetch(base / tool, lock[tool])
    return dict(state="READY", route=args.route, tools=tools, downloaded=missing,
                example="python -I -B -S connect.py example " +
                        ("correction" if args.route == "all" else args.route) +
                        (" --tools-dir " + json.dumps(args.tools_dir.replace(chr(92), "/")) if args.tools_dir else ""))


if __name__ == "__main__":
    try:
        print(json.dumps(setup()))
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, subprocess.SubprocessError) as error:
        reason = str(error) if isinstance(error, ValueError) else "Check source access, runtime and folder permissions."
        print(json.dumps(dict(state="INVALID", reason=reason)))
        raise SystemExit(2)
