"""Prepare editable, fictional exports for one check or a complete team playbook."""
import argparse
import csv
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from local_paths import local_path
import play
from library import CATALOG, INVENTORY, ROOT, checked, evaluate, plain, rt, skill
from tabular import csv_rows

TYPED = {k for k in CATALOG if (ROOT / "skills" / k / "references/input.schema.json").is_file()}


def new(path):
    if path.parent.resolve(strict=True) != path.parent.absolute() or path.is_symlink():
        raise ValueError("Choose an existing plain parent and a new folder")
    path.mkdir(exist_ok=False, mode=0o700)


def write(path, data):
    with path.open("x", encoding="utf8", newline="\n") as output:
        output.write(json.dumps(data, ensure_ascii=True, indent=2) + "\n")


def templates(name, folder, corrected):
    """Write only known example cells. No user-supplied values ever enter generated CSVs."""
    base = ROOT / "skills" / name / "examples"
    src = base / ("repaired.json" if corrected else "input.json")
    checked(src, INVENTORY["units"][name]["files"])
    packet = rt.load(src)
    spec = skill(name)[1]
    rt.validate(packet, spec)
    new(folder)
    aliases = {}
    for key, table in spec["properties"]["tables"]["properties"].items():
        fields = table["items"]["properties"]
        aliases[key] = {k: k for k in fields}
        with (folder / (key + ".csv")).open("x", encoding="utf8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(fields)
            for row in packet["tables"][key]:
                writer.writerow(json.dumps(row[k]) if type(row[k]) is bool else row[k] for k in fields)
    write(folder / "register.json", packet["control"])
    write(folder / "columns.json", {k: aliases if k == "tables" else v for k, v in packet.items() if k != "control"})
    if assemble(name, folder, folder / "register.json") != packet:
        raise ValueError("The CSV template changed a value")
    return len(aliases)


def assemble(name, folder, register):
    if folder.resolve(strict=True) != folder.absolute() or not folder.is_dir():
        raise ValueError("Choose a regular local directory")
    schema = skill(name)[1]
    spec = schema["properties"]["tables"]["properties"]
    config = rt.load(plain(folder / "columns.json"))
    if (type(config) is not dict or config.keys() != schema["properties"].keys() - {"control"}
            or type(config["tables"]) is not dict or config["tables"].keys() != spec.keys()):
        raise ValueError("Unknown header map")
    rows = {key: csv_rows(folder, key, config["tables"][key], shape) for key, shape in spec.items()}
    data = dict(config, control=rt.load(plain(register)), tables=rows)
    rt.validate(data, schema)
    rt.require(len(json.dumps(data, separators=(",", ":")).encode()) <= rt.LIMIT, "INPUT_SIZE")
    rt.coverage(data)
    return data


def agenda(name, folder, corrected):
    recipe = play.recipes()[name]
    new(folder)
    plan = play.template(recipe)
    for job in plan["jobs"]:
        skill_id = job["skill"]
        filenames = CATALOG[skill_id]["input"].split()
        base = ROOT / "skills" / skill_id / "examples"
        new(folder / skill_id)
        paths = play.practice_files(skill_id) if corrected else [base / name for name in filenames]
        for dest, src in zip(job["files"], paths, strict=True):
            with (folder / dest).open("xb") as out:
                out.write(plain(src).read_bytes())
    write(folder / "review.json", plan)
    return len(plan["jobs"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--skill", choices=sorted(TYPED))
    choice.add_argument("--play", choices=sorted(play.recipes()))
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--templates", type=local_path, help="Create fictional inputs in a new folder")
    action.add_argument("--read", type=local_path, help="Check mapped columns using the selected skill")
    parser.add_argument("--register", type=local_path, help="Use an independently assembled population control")
    parser.add_argument("--repaired", action="store_true", help="Use the second fictional example")
    parser.add_argument("--aggregate", action="store_true", help="Omit record details")
    parser.add_argument("--emit-input", action="store_true", help="Print mapped input JSON instead of a review")
    args = parser.parse_args()
    if args.templates and any((args.register, args.aggregate, args.emit_input)):
        parser.error("Choose a template without input options")
    if args.read and (args.play or args.repaired or not args.register or (args.emit_input and args.aggregate)):
        parser.error("Use --skill with --read and --register, plus at most one output mode")
    try:
        if args.templates:
            if args.skill:
                count = templates(args.skill, args.templates, args.repaired)
                print(f"Created {count} fictional CSV tables, a header map and a sample register")
            else:
                count = agenda(args.play, args.templates, args.repaired)
                print(f"Created {count} fictional jobs with a review.json agenda")
        else:
            data = assemble(args.skill, args.read, args.register)
            output = data if args.emit_input else evaluate(args.skill, data, aggregate=args.aggregate)
            print(json.dumps(output, indent=2, allow_nan=False))
    except rt.Hold as exc:
        print(json.dumps(dict(state="HOLD", population="UNVERIFIED", reason=str(exc), authority="none")))
        raise SystemExit(2)
    except (ValueError, TypeError, OverflowError, RecursionError, OSError, KeyError, csv.Error):
        parser.error("Review the local paths, register, column map and table shapes. Destination must be new.")


if __name__ == "__main__":
    main()
