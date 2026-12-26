"""Verify and replay the offline fictional quarter, or build a fresh local ZIP."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
HUB = "ai-gtm-co/revenue-skills"
INDEX = HUB + "/examples/quarter/manifest.json"
RUNNER = HUB + "/quarter.py"
INDEX_SHA256 = "0f61ff64aca6b05f031372da1a065a1f696e54ae3cd83e8db56f1ee94524a712"


def digest(raw):
    return sha256(raw).hexdigest()


def inventory():
    raw = (ROOT / INDEX).read_bytes()
    if digest(raw) != INDEX_SHA256:
        raise ValueError("manifest")
    manifest = json.loads(raw)
    files = {INDEX: raw, RUNNER: Path(__file__).read_bytes()}
    for project, edition in manifest["products"].items():
        for name, expected in edition["files"].items():
            key = project + "/" + name
            path = ROOT / key
            if path.resolve() != path or not path.is_file() or path.stat().st_size > 2**20:
                raise ValueError(key)
            data = path.read_bytes()
            if digest(data) != expected:
                raise ValueError(key)
            files[key] = data
    return manifest, files


def verify(manifest, files):
    # Import only the verified subset. Extra checkout files cannot shadow modules.
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        for name, raw in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        sys.path[:0] = [str(root / name) for name in manifest["products"]]
        import quarter_engine
        result = quarter_engine.replay()
        expected = manifest["expected"]
        if ([s["summary"] for s in result["snapshots"]] != expected["snapshots"]
                or quarter_engine.fingerprint(result["comparison"]) != expected["comparison_sha256"]):
            raise ValueError("states, owners or evidence differ")
        return result


def package(files, output, result):
    path = output.absolute()
    if (path.suffix.lower() != ".zip" or path.resolve() != path
            or any((p / ".git").exists() for p in path.parents)):
        raise ValueError("use a fresh ZIP path outside Git")
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name, data in sorted(files.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    # Only our fixed inventory can enter this extractor. Verify before writing.
    with TemporaryDirectory() as tmp, ZipFile(buffer) as archive:
        if archive.namelist() != sorted(files):
            raise ValueError("inventory")
        archive.extractall(tmp)
        run = subprocess.run([sys.executable, "-I", "-B", "-S", RUNNER, "--json"],
                             cwd=tmp, check=True, timeout=90, capture_output=True)
        if json.loads(run.stdout) != result:
            raise ValueError("extracted replay")
    data = buffer.getvalue()
    with path.open("xb") as stream:
        stream.write(data)
    return dict(archive_sha256=digest(data), manifest_sha256=INDEX_SHA256,
                files=len(files), clean_replay=True, usability="unverified")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--package", type=Path, metavar="NEW.zip")
    group.add_argument("--week", type=int, choices=range(1, 14))
    group.add_argument("--comparison", action="store_true")
    group.add_argument("--json", action="store_true", help="full multi-owner evidence")
    parser.add_argument("--role", choices=("manager", "controller", "seller", "evidence"))
    parser.add_argument("--seller", choices=("seller-a", "seller-b"))
    args = parser.parse_args()
    if (args.role and not args.week) or (args.role == "seller") != bool(args.seller):
        parser.error("select a week and use --role seller with exactly one --seller")
    try:
        manifest, files = inventory()
        result = verify(manifest, files)
        weeks = result["snapshots"]
        if args.package:
            output = package(files, args.package, result)
        elif args.week:
            cut = weeks[args.week-1]
            output = cut if args.role == "evidence" else cut["views"][args.seller or args.role or "manager"]
        elif args.comparison:
            output = result["comparison"]
        elif args.json:
            output = result
        else:
            print("Fictional R-17 | operator usability unverified | no authority or external actions")
            for cut in weeks:
                print("{id} {date} {event} {state} {next_owner} {evidence_sha256}".format(**cut["summary"]))
            return 0
        print(json.dumps(output, indent=2, sort_keys=True))
        return 0
    except (KeyError, ValueError, TypeError, OSError, ImportError, subprocess.SubprocessError) as exc:
        print(f"UNVERIFIED: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
