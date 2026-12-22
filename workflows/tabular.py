"""Convert approved CSV exports to a controlled review. Templates contain fictional data only."""
import argparse
import csv
from io import StringIO
import json
from pathlib import Path
import re
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from book import BOOK, HERE, review
from library import rt, plain

TABLES = BOOK["properties"]["tables"]["properties"]
CAMPAIGNS = rt.load(HERE.parent / "schemas/campaign-paths.schema.json")


def cell(text, rule):
    kind = rule["type"]
    if isinstance(kind, list):
        if text == "" and "null" in kind:
            return None
        kind = kind[0]
    if kind == "boolean":
        return {"true": True, "false": False}[text]
    if kind == "integer":
        if not re.fullmatch(r"0|[1-9][0-9]{0,12}", text):
            raise ValueError("Integer minor units required")
        return int(text)
    return text


def csv_rows(source, name, aliases, spec):
    fields = spec["items"]["properties"]
    if (not isinstance(aliases, dict) or aliases.keys() != fields.keys()
            or any(type(v) is not str or not v.strip() for v in aliases.values())
            or len(set(aliases.values())) != len(aliases)):
        raise ValueError("Expected a one-to-one header map")
    file = plain(source / (name + ".csv"))
    with file.open("rb") as handle:
        raw = handle.read(rt.LIMIT + 1)
    if len(raw) > rt.LIMIT:
        raise ValueError("Export too large")
    reader = csv.reader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    first = next(reader, [])
    if len(first) != len(aliases) or set(first) != set(aliases.values()):
        raise ValueError("Ambiguous, missing or extra column")
    positions = {f: first.index(v) for f, v in aliases.items()}
    rows = []
    for row in reader:
        if len(row) != len(first) or len(rows) >= spec["maxItems"]:
            raise ValueError("Invalid record")
        rows.append({f: cell(row[positions[f]], rule) for f, rule in fields.items()})
    rt.validate(rows, spec)
    return rows


def read_export(folder, schema=BOOK):
    definitions = schema["properties"]["tables"]["properties"]
    if not folder.is_dir() or folder.resolve() != folder.absolute():
        raise ValueError("Local directory required")
    config = rt.load(plain(folder / "columns.json"))
    if (type(config) is not dict or config.keys() != schema["properties"].keys()
            or type(config["tables"]) is not dict or config["tables"].keys() != definitions.keys()):
        raise ValueError("Unknown mapping format")
    tables = {}
    for name, aliases in config["tables"].items():
        try:
            tables[name] = csv_rows(folder, name, aliases, definitions[name])
        except (OSError, csv.Error, KeyError, ValueError, TypeError, OverflowError):
            raise ValueError(name) from None
    data = {**config, "tables": tables}
    rt.validate(data, schema)
    if len(json.dumps(data, separators=(",", ":")).encode()) > rt.LIMIT:
        raise ValueError("Book too large")
    return data


def templates(folder, *, campaigns=False):
    # Create only a new, named directory. Never export supplied rows to CSV.
    if folder.parent.resolve(strict=True) != folder.parent.absolute() or folder.is_symlink():
        raise ValueError("Local parent required")
    if type(campaigns) is not bool:
        raise ValueError("Fictional exports only")
    schema = CAMPAIGNS if campaigns else BOOK
    name = "campaigns.json" if campaigns else "book.json"
    data = rt.load(plain(HERE / "examples" / name))
    rt.validate(data, schema)
    properties = {k: v["items"]["properties"] for k, v in schema["properties"]["tables"]["properties"].items()}
    folder.mkdir(mode=0o700, exist_ok=False)
    aliases = {name: {k: k for k in fields} for name, fields in properties.items()}
    with (folder / "columns.json").open("x", encoding="utf8", newline="\n") as f:
        f.write(json.dumps({**data, "tables": aliases}, indent=2) + "\n")
    for table, rows in data["tables"].items():
        with (folder / (table + ".csv")).open("x", encoding="utf8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(properties[table])
            for row in rows:
                writer.writerow(json.dumps(row[k]) if type(row[k]) is bool else row[k] for k in properties[table])
    if read_export(folder, schema) != data:
        raise ValueError("Template round trip failed")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    selected = cli.add_mutually_exclusive_group(required=True)
    selected.add_argument("--templates", type=Path, help="Write a fictional set to a new folder")
    selected.add_argument("--campaign-templates", type=Path, help="Write three fictional campaign tables")
    selected.add_argument("--read", type=Path, help="Read 12 CSV files with columns.json")
    cli.add_argument("--control", type=Path, help="Require an independent control for a review")
    cli.add_argument("--emit-book", action="store_true", help="Print all checked input rows instead of totals")
    opt = cli.parse_args()
    if bool(opt.read) != bool(opt.control) or (not opt.read and opt.emit_book):
        cli.error("Use a template option alone or pair --read with --control")
    try:
        if opt.templates or opt.campaign_templates:
            templates(opt.templates or opt.campaign_templates, campaigns=bool(opt.campaign_templates))
            count = 12 if opt.templates else 3
            print(f"Created and checked {count} synthetic tables and a header map. Supply the control separately.")
            return
        data = read_export(opt.read)
        result = review(data, rt.load(plain(opt.control)), aggregate=True)
        result["mode"] = "local"
        if opt.emit_book:
            if result["population"] != "CHECKED":
                cli.error("Cannot emit an unverified population. Review the aggregate result first.")
            print(json.dumps(data, separators=(",", ":")))
        else:
            print(json.dumps(result, indent=2, sort_keys=True))
    except (csv.Error, OSError, ValueError, KeyError, TypeError, OverflowError, RecursionError, sqlite3.Error) as err:
        name = str(err) if type(err) is ValueError and str(err) in TABLES else None
        cli.error("Check " + name + ".csv and its header map" if name else
                  "Check the directory, new destination, mappings and control against the input contracts")


if __name__ == "__main__":
    main()
