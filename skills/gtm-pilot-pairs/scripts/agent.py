"""Run the existing specialist handoff on explicitly selected local files."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CARD = json.loads((HERE.parent / "references" / "decision.json").read_bytes())
FILES = CARD["files"]
CODES = {"REVIEW": 0, "INVALID": 2, "HOLD": 3}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError


def regular(name):
    file = Path(name)
    absolute = Path(os.path.abspath(file))
    if (str(file).startswith(("//", "\\\\")) or file.resolve(strict=True) != absolute
            or not absolute.is_file() or absolute.is_symlink()):
        raise ValueError
    return str(absolute)


def main():
    cli = Parser(description=__doc__, allow_abbrev=False)
    inputs = cli.add_mutually_exclusive_group()
    inputs.add_argument("--describe", action="store_true", help="Show input order and decision boundary")
    inputs.add_argument("--folder", help="Local folder with the documented input names")
    inputs.add_argument("--files", nargs=len(FILES), metavar="FILE", help="In order: " + ", ".join(FILES))
    inputs.add_argument("--demo", action="store_true", help="Run the fictional example")
    args = cli.parse_args()
    if args.folder is None and not args.files and not args.demo:
        return dict(skill=CARD["skill"], question=CARD["ask"], files=FILES, guidance="references/input.md",
                    measures=CARD["metrics"], boundary=CARD["protect"], exits=CODES)
    if args.demo:
        paths = ["--demo"]
    else:
        if args.folder == "":
            raise ValueError
        paths = [regular(f) for f in (args.files or [Path(args.folder) / name for name in FILES])]
    result = subprocess.run([sys.executable, "-I", "-B", "-S", HERE / "handoff.py", *paths],
                            stdin=subprocess.DEVNULL, capture_output=True, timeout=75, cwd=HERE.parent)
    if result.returncode or result.stderr:
        raise ValueError
    value = json.loads(result.stdout)
    if (value["skill"] != CARD["skill"] or value["authority"] != "none" or value["external_actions"] != 0
            or value["mode"] != ("synthetic" if args.demo else "local") or value["state"] not in {"HOLD", "REVIEW"}):
        raise ValueError
    return dict(value, schema="agent-review/1", boundary=CARD["protect"])


if __name__ == "__main__":
    try:
        report = main()
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError):
        report = dict(schema="agent-review/1", skill=CARD["skill"], state="INVALID", files=FILES,
                      error="Check file order, the runtime and references/input.md. No decision is available.",
                      authority="none", external_actions=0)
    print(json.dumps(report, allow_nan=False, indent=2))
    sys.exit(CODES[report["state"]] if "state" in report else 0)
