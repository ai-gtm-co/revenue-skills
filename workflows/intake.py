"""Select reviewed columns from wide CRM exports without introducing guessed joins or amount units."""
import argparse
import csv
from decimal import Decimal
import io
import json
import os
from pathlib import Path
import re
import sys
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parent))
from local_paths import local_path
from export_receipt import comparison
from exports import TYPED
from library import ROOT, INVENTORY, checked, plain, rt, skill
from tabular import cell


class Block(ValueError):
    def __init__(self, code, table=None, field=None, record=None):
        self.detail = {"reason": code}
        for k, v in (("table", table), ("field", field), ("record_number", record)):
            if v is not None:
                self.detail[k] = v


def need(condition, code, *where):
    if not condition:
        raise Block(code, *where)


def encode(data):
    return (json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def csv_bytes(rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def value_of(value):
    if value is None:
        return ""
    if type(value) is bool:
        return "true" if value else "false"
    return str(value)


def write_new(target, files):
    # No input file is ever overwritten. The last file is the configuration for a complete set.
    d = Path(os.path.abspath(target))
    need(d.resolve() == d and not d.is_relative_to(ROOT) and d.parent.is_dir()
         and not d.exists() and not d.is_symlink(), "CHOOSE_NEW_FOLDER")
    d.mkdir(mode=0o700)
    for name, raw in files.items():
        dest = d / name
        need(dest.parent == d and dest.resolve() == dest, "CHECK_DESTINATION")
        fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as out:
            out.write(raw)


def kind(rule):
    return rule["type"][0] if type(rule["type"]) is list else rule["type"]


def practice(name):
    source = ROOT / "skills" / name / "examples" / "input.json"
    checked(source, INVENTORY["units"][name]["files"])
    packet = rt.load(plain(source))
    schema = skill(name)[1]
    rt.validate(packet, schema)
    plan = {k: v for k, v in packet.items() if k not in ("control", "tables")}
    plan["tables"] = {}
    files = {}
    for table, spec in schema["properties"]["tables"]["properties"].items():
        mapping = {}
        for key, rule in spec["items"]["properties"].items():
            fmt = "major-2" if kind(rule) == "integer" and key.endswith("_minor") else "exact"
            mapping[key] = {"header": "Export " + key.replace("_", " "), "format": fmt}
        plan["tables"][table] = {"fields": mapping, "discard": ["Unused note"]}
        rows = [[v["header"] for v in mapping.values()] + ["Unused note"]]
        for row in packet["tables"][table]:
            result = []
            for key, col in mapping.items():
                v = row[key]
                result.append(f"{v // 100}.{v % 100:02d}" if col["format"] == "major-2"
                              and v is not None else value_of(v))
            rows.append(result + ["Fictional extra field"])
        files[table + ".csv"] = csv_bytes(rows)
    files["practice-register.json"] = encode(packet["control"])
    files["projection.json"] = encode(plan)
    return files


def header_id(text):
    return unicodedata.normalize("NFKC", text).strip().casefold()


def header_ok(text):
    return (type(text) is str and 0 < len(text) <= 240 and text.strip() == text
            and all(unicodedata.category(c)[0] != "C" for c in text))


def column_positions(headers, table, mapping, rules):
    need(type(mapping) is dict and set(mapping) == {"fields", "discard"}
         and type(mapping["discard"]) is list and type(mapping["fields"]) is dict
         and mapping["fields"].keys() == rules.keys(), "COLUMN_PLAN", table)
    cols = mapping["fields"]
    for key, rule in rules.items():
        col = cols[key]
        need(type(col) is dict and set(col) == {"header", "format"} and header_ok(col["header"]),
             "COLUMN_PLAN", table, key)
        fmt = col["format"]
        need(fmt == "exact" or fmt == "major-2" and key.endswith("_minor") and kind(rule) == "integer"
             or fmt == "yes-no" and kind(rule) == "boolean", "UNSUPPORTED_FORMAT", table, key)
    selected = [v["header"] for v in cols.values()] + mapping["discard"]
    for fields in (selected, headers):
        need(1 <= len(fields) <= 512 and all(header_ok(v) for v in fields)
             and len({header_id(v) for v in fields}) == len(fields), "AMBIGUOUS_HEADERS", table)
    need(set(selected) == set(headers), "HEADER_DRIFT", table)
    return {key: headers.index(col["header"]) for key, col in cols.items()}


def convert(raw, fmt, rule):
    if raw and fmt == "major-2":
        # Decimal text in one declared currency. No grouping, exponent, rounding, FX or inferred scale.
        if not re.fullmatch(r"(?:0|[1-9][0-9]{0,10})(?:\.[0-9]{1,2})?", raw):
            raise ValueError
        raw = str(int(Decimal(raw) * 100))
    if raw and fmt == "yes-no":
        raw = {"yes": "true", "no": "false"}[raw]
    if raw.lstrip().startswith(("=", "@", "+", "-")) or any(c in raw for c in "\r\n\t\0"):
        raise ValueError
    value = cell(raw, rule)
    rt.validate(value, rule)
    return value


def project(name, source, register):
    root = Path(os.path.abspath(source))
    need(root.is_dir() and root.resolve() == root, "REGULAR_FOLDER")
    plan = rt.load(plain(root / "projection.json"))
    control = rt.load(plain(Path(os.path.abspath(register))))
    schema = skill(name)[1]
    tables = schema["properties"]["tables"]["properties"]
    need(type(plan) is dict and plan.keys() == schema["properties"].keys() - {"control"}
         and type(plan.get("tables")) is dict and plan["tables"].keys() == tables.keys()
         and plan["schema"] == name + "/1", "PLAN_SCOPE")
    rows, mapping, files, counts = {}, {}, {}, {}
    for key, spec in tables.items():
        table = plan["tables"][key]
        rules = spec["items"]["properties"]
        with plain(root / (key + ".csv")).open("rb") as stream:
            raw = stream.read(rt.LIMIT + 1)
        need(0 < len(raw) <= rt.LIMIT, "SOURCE_SIZE", key)
        reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
        headers = next(reader, [])
        positions = column_positions(headers, key, table, rules)
        rows[key] = []
        for number, row in enumerate(reader, 1):
            need(len(row) == len(headers) and number <= spec["maxItems"], "RECORD_SHAPE", key, None, number)
            out = {}
            for field, rule in rules.items():
                try:
                    out[field] = convert(row[positions[field]], table["fields"][field]["format"], rule)
                except (ValueError, TypeError, KeyError, OverflowError):
                    raise Block("CELL_FORMAT", key, field, number) from None
            rows[key].append(out)
        mapping[key] = {k: k for k in rules}
        counts[key] = {"rows": len(rows[key]), "kept": len(rules), "discarded": len(table["discard"])}
        files[key + ".csv"] = csv_bytes([list(rules)] + [[value_of(v) for v in row.values()] for row in rows[key]])
    packet = {**plan, "tables": rows, "control": control}
    rt.validate(packet, schema)
    need(len(json.dumps(packet, separators=(",", ":")).encode()) <= rt.LIMIT, "PACKET_SIZE")
    rt.coverage(packet)
    files["columns.json"] = encode({**plan, "tables": mapping})
    return files, counts


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--skill", required=True, choices=sorted(TYPED))
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--init", type=local_path, help="Prepare a new fictional wide export and map")
    mode.add_argument("--source", type=local_path, help="Folder containing projection.json and named CSVs")
    cli.add_argument("--register", type=local_path, help="Population control supplied by a separate steward")
    cli.add_argument("--out", type=local_path, help="New folder outside the project. Without it, inspect only.")
    args = cli.parse_args()
    envelope = {"skill": args.skill, "external_actions": 0, "authority": "none"}
    try:
        if args.init:
            need(not (args.register or args.out), "UNEXPECTED_OPTION")
            write_new(args.init, practice(args.skill))
            print(json.dumps(dict(envelope, state="COPIED", fictional=True)))
            return 0
        need(args.register is not None, "REGISTER_REQUIRED")
        files, counts = project(args.skill, args.source, args.register)
        if args.out:
            write_new(args.out, files)
        print(json.dumps(dict(envelope, state="MAPPED" if args.out else "CHECKED",
                              tables=counts, unchecked=["Source independence", "Business decision"]), indent=2))
        return 0
    except Block as exc:
        failure = exc.detail
    except rt.Hold:
        print(json.dumps(dict(envelope, state="UNVERIFIED", reason="CHECK_CONTROL_OR_POPULATION")))
        return 4
    except (ValueError, TypeError, KeyError, OSError, RuntimeError, OverflowError, csv.Error):
        failure = {"reason": "CHECK_FILE_OR_SCHEMA"}
    print(json.dumps(dict(envelope, state="INVALID", **failure)))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
