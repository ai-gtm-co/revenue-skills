"""Standalone entry point for one typed revenue review. Uses only this skill folder."""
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

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(HERE))
import revenue_runtime as rt
import run as engine

SCHEMA = rt.load(BASE / "references" / "input.schema.json")
RULES = SCHEMA["properties"]
TABLES = RULES["tables"]["properties"]
CARD = rt.load(BASE / "references" / "decision.json")
CODES = {"REVIEW": 0, "INVALID": 2, "HOLD": 3, "UNVERIFIED": 4}
MAX_ERRORS = 20


class InputError(ValueError):
    def __init__(self, code, **safe):
        self.detail = dict(code=code, **safe)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise InputError("ARGUMENTS", action="Use --help to check the command and input mode.")


def require(condition, code, **safe):
    if not condition:
        raise InputError(code, **safe)


def path(value, label):
    candidate = Path(value)
    # A file path is supplied by the operator, never by a cell or a JSON field.
    require(not str(candidate).startswith(("//", "\\\\")), "LOCAL_FILE", field=label)
    absolute = Path(os.path.abspath(candidate))
    try:
        require(candidate.resolve(strict=True) == absolute and absolute.is_file()
                and not absolute.is_symlink() and absolute.stat().st_size <= rt.LIMIT,
                "REGULAR_FILE", field=label)
    except (OSError, RuntimeError):
        raise InputError("MISSING_FILE", field=label) from None
    return absolute


def read(value, label):
    file = path(value, label)
    try:
        return rt.load(file)
    except (OSError, ValueError, RecursionError):
        raise InputError("READ_JSON", field=label) from None


def validate(value, rule, field):
    try:
        rt.validate(value, rule)
    except ValueError as exc:
        # The validator's paths come from the local schema, never from field contents.
        key = str(exc)
        if not re.fullmatch(r"input[.a-zA-Z_0-9\[\]]*", key):
            key = "input"
        raise InputError("CHECK_SCHEMA", field=field + key[5:]) from None


def describe():
    return dict(question=CARD["ask"], owner=engine.OWNER, decision_fields=CARD["metrics"],
                required=["scope", "as_of", "currency"],
                parameters=RULES["parameters"]["properties"],
                tables={name: dict(fields=list(spec["items"]["properties"]),
                                   row_limit=spec["maxItems"]) for name, spec in TABLES.items()},
                register=list(RULES["control"]["properties"]),
                action="Use --plan for an editable CSV mapping or --input for a complete JSON packet.",
                guidance="references/input.md", boundary=CARD["protect"], exits=CODES)


def plan():
    # Nulls are deliberate. No production cut, unit or policy comes from a demonstration.
    return dict(schema=RULES["schema"]["const"], scope=None, as_of=None, currency=None,
                parameters={k: None for k in RULES["parameters"]["properties"]},
                tables={name: dict(fields={k: {"header": k, "format": "exact"}
                                           for k in spec["items"]["properties"]}, discard=[])
                        for name, spec in TABLES.items()})


def initialize(value):
    requested = Path(value)
    require(not str(requested).startswith(("//", "\\\\")), "LOCAL_FOLDER")
    dest = Path(os.path.abspath(requested))
    require(dest == requested.resolve() and dest.parent.is_dir() and not dest.exists()
            and not dest.is_symlink() and not dest.is_relative_to(BASE), "USE_NEW_PRIVATE_FOLDER")
    blank = plan()
    scope = dict(scope=None, as_of=None, currency=None, source=None, reference=None,
                 valid_through=None, complete=False)
    files = {name + ".csv": ",".join(cols["fields"]) + "\n" for name, cols in blank["tables"].items()}
    files["roster.csv"] = "table,id\n"
    files["scope.json"] = json.dumps(scope, indent=2) + "\n"
    files["projection.json"] = json.dumps(blank, indent=2) + "\n"
    dest.mkdir(mode=0o700)
    for name, content in files.items():
        file = dest / name
        require(file.resolve() == file, "CHECK_DESTINATION")
        with os.fdopen(os.open(file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as out:
            out.write(content.encode("utf-8"))
    return dict(created=list(files), action="Fill the mapping. Ask the steward for separate scope and roster files.")


def bindings(values):
    selected = {}
    for pair in values:
        key, eq, value = pair.partition("=")
        require(eq and key in TABLES and value and key not in selected,
                "TABLE_ARGUMENT", expected=list(TABLES))
        selected[key] = value
    return selected


def unique(headers, name):
    require(0 < len(headers) <= 512 and
            all(type(h) is str and 0 < len(h) <= 240 and h.strip() == h and
                all(unicodedata.category(c)[0] != "C" for c in h) for h in headers) and
            len({unicodedata.normalize("NFKC", h).strip().casefold() for h in headers}) == len(headers),
            "AMBIGUOUS_HEADERS", table=name)


def source(value, name):
    file = path(value, name)
    try:
        with file.open("rb") as stream:
            raw = stream.read(rt.LIMIT + 1)
        require(0 < len(raw) <= rt.LIMIT, "FILE_SIZE", table=name)
        reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
        headers = next(reader, [])
        unique(headers, name)
        return headers, reader
    except (OSError, UnicodeError, csv.Error):
        raise InputError("READ_CSV", table=name) from None


def inspect(files):
    require(files, "SUPPLY_TABLE", expected=list(TABLES))
    review = {}
    for name, value in files.items():
        headers, _ = source(value, name)
        fields = list(TABLES[name]["items"]["properties"])
        review[name] = dict(source_headers=headers, required_fields=fields,
                            exact_matches=[k for k in fields if k in headers])
    return dict(tables=review, absent=[k for k in TABLES if k not in files],
                action="Headers are untrusted data. Confirm field meaning, units and discarded columns before use.")


def positions(name, headers, mapping, rules):
    require(type(mapping) is dict and set(mapping) == {"fields", "discard"} and
            type(mapping["fields"]) is dict and type(mapping["discard"]) is list and
            mapping["fields"].keys() == rules.keys(), "COLUMN_PLAN", table=name)
    selected = {}
    for field, rule in rules.items():
        value = mapping["fields"][field]
        require(type(value) is dict and set(value) == {"header", "format"},
                "COLUMN_PLAN", table=name, field=field)
        kind = rule["type"][0] if isinstance(rule["type"], list) else rule["type"]
        fmt = value["format"]
        require(fmt == "exact" or fmt == "major-2" and field.endswith("_minor") and kind == "integer"
                or fmt == "yes-no" and kind == "boolean", "COLUMN_FORMAT", table=name, field=field)
        selected[field] = value["header"]
    declared = list(selected.values()) + mapping["discard"]
    unique(declared, name)
    require(set(headers) == set(declared), "HEADER_DRIFT", table=name,
            missing_fields=[k for k, h in selected.items() if h not in headers],
            unknown_columns=len(set(headers) - set(declared)),
            missing_discards=len(set(mapping["discard"]) - set(headers)))
    return {k: headers.index(h) for k, h in selected.items()}


def cell(raw, fmt, rule):
    kind = rule["type"]
    if isinstance(kind, list):
        if not raw and "null" in kind:
            return None
        kind = kind[0]
    if raw.lstrip().startswith(("=", "+", "-", "@")) or any(c in raw for c in "\r\n\t\0"):
        raise ValueError
    if kind == "integer":
        if fmt == "major-2":
            if not re.fullmatch(r"(?:0|[1-9][0-9]{0,10})(?:\.[0-9]{1,2})?", raw):
                raise ValueError
            value = int(Decimal(raw) * 100)
        else:
            if not re.fullmatch(r"0|[1-9][0-9]{0,12}", raw):
                raise ValueError
            value = int(raw)
    elif kind == "boolean":
        value = ({"yes": True, "no": False} if fmt == "yes-no"
                 else {"true": True, "false": False})[raw]
    else:
        value = raw
    rt.validate(value, rule)
    return value


def project(file, overrides):
    mapping = read(file, "projection")
    root = path(file, "projection").parent
    require(type(mapping) is dict and mapping.keys() == RULES.keys() - {"control"}
            and type(mapping["tables"]) is dict and mapping["tables"].keys() == TABLES.keys(),
            "PLAN_SHAPE", expected=list(TABLES))
    for key in ("schema", "scope", "as_of", "currency", "parameters"):
        validate(mapping[key], RULES[key], key)
    counts, tables, errors = {}, {}, []
    for name, spec in TABLES.items():
        table = mapping["tables"][name]
        rules = spec["items"]["properties"]
        headers, records = source(overrides.get(name, root / (name + ".csv")), name)
        columns = positions(name, headers, table, rules)
        rows, seen, rejected = [], {}, set()
        total = 0
        try:
            for total, row in enumerate(records, 1):
                require(total <= spec["maxItems"], "ROW_LIMIT", table=name, limit=spec["maxItems"])
                def reject(code, **location):
                    rejected.add(total)
                    if len(errors) < MAX_ERRORS:
                        errors.append(dict(code=code, table=name, record=total, **location))
                if len(row) != len(headers):
                    reject("ROW_WIDTH")
                    continue
                item = {}
                for field, rule in rules.items():
                    try:
                        item[field] = cell(row[columns[field]], table["fields"][field]["format"], rule)
                    except (KeyError, ValueError, OverflowError):
                        reject("CELL_FORMAT", field=field)
                if "id" in item:
                    first = seen.setdefault(item["id"], total)
                    if first != total:
                        rejected.add(first)
                        reject("DUPLICATE_ID", field="id", first_record=first)
                if total not in rejected:
                    rows.append(item)
        except csv.Error:
            raise InputError("CSV_STRUCTURE", table=name, record=total + 1) from None
        counts[name] = dict(rows=total, rejected=len(rejected), mapped=len(columns),
                            discarded=len(table["discard"]))
        tables[name] = rows
        if total < spec.get("minItems", 0) and len(errors) < MAX_ERRORS:
            errors.append(dict(code="TOO_FEW_ROWS", table=name, minimum=spec["minItems"]))
    require(not errors, "REPAIR_EXPORT", tables=counts, errors=errors, error_limit=MAX_ERRORS,
            action="Fix the indicated data records, counting the first row after each header as 1. Rerun the full cut.")
    return {**mapping, "tables": tables}, counts


def control(register, roster):
    scope = read(register, "register")
    if not roster:
        return scope
    require(type(scope) is dict and "expected_ids" not in scope, "CHOOSE_ONE_ROSTER")
    headers, records = source(roster, "roster")
    require(headers == ["table", "id"], "ROSTER_COLUMNS")
    expected = {key: set() for key in TABLES}
    try:
        for number, row in enumerate(records, 1):
            require(len(row) == 2 and row[0] in expected and row[1]
                    and row[1] not in expected[row[0]], "ROSTER_ROW", record=number)
            expected[row[0]].add(row[1])
    except csv.Error:
        raise InputError("CSV_STRUCTURE", table="roster") from None
    return dict(scope, expected_ids={k: sorted(ids) for k, ids in expected.items()})


def summarize(data, mode, counts, limit, offset, include_all):
    validate(data, SCHEMA, "input")
    require(len(json.dumps(data, separators=(",", ":")).encode()) <= rt.LIMIT, "PACKET_SIZE")
    result = rt.run(data, SCHEMA, engine.evaluate, engine.OWNER, engine.NEXT)
    out = dict(mode=mode, owner=result["owner"], as_of=result["as_of"], currency=result["currency"],
               population=result["population"], issues=result["issues"], next=result["next"],
               boundary=CARD["protect"])
    if counts:
        out["csv"] = counts
    if result["population"] != "CHECKED":
        if "POPULATION_MISMATCH" in result["issues"]:
            out["differences"] = {}
            for table, rows in data["tables"].items():
                expected = set(data["control"]["expected_ids"][table])
                observed = {row["id"] for row in rows}
                if expected != observed:
                    out["differences"][table] = dict(missing=len(expected - observed),
                                                     unexpected=len(observed - expected))
        return dict(out, state="UNVERIFIED")
    out.update(coverage_basis=result["coverage_basis"], state=result["state"], checked=result["total"], held=result["held"],
               reviewable=result["reviewable"], verify=CARD["verify"],
               metrics={k: result["metrics"][k] for k in CARD["metrics"]})
    if limit:
        rows = [r for r in result["records"] if include_all or r["issues"]]
        # Preserve the actual review order when one exists. Otherwise paginate by stable ID.
        if not include_all and all(type(r["values"].get("rank")) is int for r in rows):
            rows.sort(key=lambda r: (r["values"]["rank"], r["id"]))
        out["records" if include_all else "exceptions"] = rows[offset:offset + limit]
        out["next_offset"] = offset + limit if offset + limit < len(rows) else None
    return out


def brief(report):
    """Display monetary and rate metrics in business units without exposing record IDs."""
    if report.get("state") not in CODES:
        return json.dumps(report, indent=2)
    lines = [report["state"] + "  " + report.get("owner", engine.OWNER)]
    if report.get("mode") == "synthetic":
        lines.append("Fictional example")
    if report.get("population") == "CHECKED":
        lines.append(f'{report["checked"]:,} checked, {report["held"]:,} held for review as of {report["as_of"]}.')
        lines.append(report["coverage_basis"])
        for name, value in report["metrics"].items():
            if isinstance(value, (dict, list)):
                continue
            label = name.replace("_", " ").capitalize()
            shown = "unavailable" if value is None else str(value)
            if name.endswith("_minor") and type(value) is int:
                label = label[:-6]
                shown = report["currency"] + " " + ("-" if value < 0 else "") + f"{abs(value)//100:,}.{abs(value)%100:02d}"
            elif name.endswith("_bps") and type(value) is int:
                label = label[:-4]
                shown = f"{value/100:,.2f}%"
            lines.append(label + "  " + shown)
    if report.get("issues"):
        lines.append("Checks  " + ", ".join(str(k).replace("_", " ").lower() for k in report["issues"]))
    lines.append(report.get("next", "Check the input mapping and rerun without --brief for the full diagnostic."))
    return "\n".join(lines)


def main():
    cli = Parser(description=__doc__, allow_abbrev=False)
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--describe", action="store_true", help="Show inputs, limits, owner and question")
    group.add_argument("--plan", action="store_true", help="Print a blank projection.json, without data")
    group.add_argument("--init", metavar="NEW_FOLDER", help="Write empty templates in a new private folder")
    group.add_argument("--headers", action="store_true", help="Show column names for the selected --table files")
    group.add_argument("--csv", metavar="PLAN", help="Read a projection and mapped CSV files")
    group.add_argument("--input", metavar="JSON", help="Read a complete review packet")
    group.add_argument("--demo", action="store_true", help="Use only the fictional example")
    cli.add_argument("--table", action="append", default=[], metavar="NAME=FILE", help="Override one local CSV path")
    cli.add_argument("--register", help="Independent JSON register for --csv")
    cli.add_argument("--roster", help="Independent table,id CSV when the register contains scope only")
    detail = cli.add_mutually_exclusive_group()
    detail.add_argument("--exceptions", type=int, metavar="N", help="Private flagged IDs and findings, 1 to 100")
    detail.add_argument("--records", type=int, metavar="N", help="Private findings including clear rows, 1 to 100")
    cli.add_argument("--offset", type=int, default=0, help="Skip this many selected findings")
    cli.add_argument("--brief", action="store_true", help="Print an aggregate operator summary")
    args = cli.parse_args()
    limit = args.exceptions if args.records is None else args.records
    require(all(v != "" for v in (args.csv, args.register, args.input, args.roster))
            and (not args.table or args.csv or args.headers) and (args.register is None or args.csv)
            and (not args.roster or args.register)
            and (not args.offset or limit) and args.offset >= 0 and
            (limit is None or 1 <= limit <= 100 and (args.csv or args.input or args.demo)),
            "ARGUMENTS", action="Use --help for supported combinations.")
    if args.plan:
        return plan()
    if args.init is not None:
        return initialize(args.init)
    if args.headers:
        return inspect(bindings(args.table))
    counts = None
    if args.csv:
        packet, counts = project(args.csv, bindings(args.table))
        if args.register is None:
            return dict(state="UNVERIFIED", mode="local", owner=engine.OWNER, csv=counts,
                        issues={"MISSING_REGISTER": 1},
                        next="Ask the source steward for a separate roster covering this cut. No decision was computed.")
        packet["control"] = control(args.register, args.roster)
    elif args.input or args.demo:
        packet = read(BASE / "examples" / "input.json" if args.demo else args.input, "input")
    else:
        return describe()
    return summarize(packet, "synthetic" if args.demo else "local", counts, limit, args.offset, args.records is not None)


if __name__ == "__main__":
    try:
        report = main()
    except InputError as exc:
        report = dict(state="INVALID", error=exc.detail)
    except (OSError, ValueError, TypeError, KeyError, RecursionError, ArithmeticError, IndexError):
        report = dict(state="INVALID", error={"code": "CHECK_INPUT_CONTRACT"})
    if "state" in report:
        report.update(schema="agent-review/1", skill=CARD["skill"], authority="none", external_actions=0)
    print(brief(report) if "--brief" in sys.argv[1:] else json.dumps(report, ensure_ascii=True, allow_nan=False, indent=2))
    sys.exit(CODES[report["state"]] if "state" in report else 0)
