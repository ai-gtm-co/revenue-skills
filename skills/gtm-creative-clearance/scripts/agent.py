"""Review a local marketing packet. A checked result always requires a human reviewer."""
from collections import Counter
import csv
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_csv as core
from agent_csv import BASE, CARD, CODES, InputError, Parser, SCHEMA, engine, require, rt


def differences(observed, expected, private):
    counts = Counter(observed)
    ids = dict(missing=sorted(set(expected) - counts.keys()), extra=sorted(counts.keys() - set(expected)),
               duplicate=sorted(key for key, count in counts.items() if count > 1))
    totals = {key: len(values) for key, values in ids.items()}
    if private:
        totals["ids"] = ids
    return totals


def project(args):
    paths = core.bindings(args.table)
    try:
        return core.project(args.csv, paths)
    except InputError as exc:
        # The shared mapper rejects duplicate rows before a packet can be evaluated.
        # For diagnosis only, compare the explicit ID columns without accepting any data.
        if (not args.register or exc.detail["code"] != "REPAIR_EXPORT"
                or not any(e["code"] == "DUPLICATE_ID" for e in exc.detail["errors"])):
            raise
        mapping = core.read(args.csv, "projection")
        control = core.control(args.register, args.roster)
        core.validate(control, core.RULES["control"], "control")
        if (not control["complete"] or control["source"].casefold() == control["reference"].casefold()
                or any(control[k] != mapping[k] for k in ("scope", "as_of", "currency"))):
            raise
        root = core.path(args.csv, "projection").parent
        diagnostics = {}
        for table, spec in core.TABLES.items():
            rules = spec["items"]["properties"]
            columns, rows = core.source(paths.get(table, root / (table + ".csv")), table)
            position = core.positions(table, columns, mapping["tables"][table], rules)["id"]
            ids = []
            for row in rows:
                require(len(row) == len(columns) and len(ids) < spec["maxItems"], "REPAIR_EXPORT")
                ids.append(core.cell(row[position], "exact", rules["id"]))
            diff = differences(ids, control["expected_ids"][table], args.private)
            if diff["missing"] or diff["extra"] or diff["duplicate"]:
                diagnostics[table] = diff
        exc.detail["differences"] = diagnostics
        raise


def review(data, review_date, private, *, private_ids=False):
    core.validate(data, SCHEMA, "input")
    require(len(json.dumps(data, separators=(",", ":")).encode()) <= rt.LIMIT, "PACKET_SIZE")
    cut = data["as_of"]
    intended = cut if review_date is None else review_date
    core.validate(intended, core.RULES["as_of"], "review_date")
    require(cut <= intended, "REVIEW_BEFORE_CUT")
    control = data["control"]
    expired = intended > control["valid_through"]

    def evaluate(tables, parameters, at):
        rt.require(not expired, "CONTROL_EXPIRED")
        if CARD["skill"] == "gtm-creative-clearance":
            return engine.evaluate(tables, parameters, at, intended)
        return engine.evaluate(tables, parameters, at)

    result = rt.run(data, SCHEMA, evaluate, engine.OWNER, engine.NEXT, aggregate=not private)
    result.update(review_date=intended, valid_through=control["valid_through"])
    if result["population"] != "CHECKED":
        result["state"] = "UNVERIFIED"
        if expired:
            result["issues"]["CONTROL_EXPIRED"] = 1
            result["next"] = "Obtain a fresh independent register covering the review date and rerun the full cut."
        if result["issues"].keys() & {"POPULATION_MISMATCH", "DUPLICATE_KEY"}:
            result["differences"] = {}
            for name, rows in data["tables"].items():
                diff = differences((row["id"] for row in rows), control["expected_ids"][name], private_ids)
                if diff["missing"] or diff["extra"] or diff["duplicate"]:
                    result["differences"][name] = dict(diff, unexpected=diff["extra"])
    if CARD["skill"] == "gtm-campaign-attribution":
        result["timing"] = "event dates only"
        if result["population"] == "CHECKED":
            result["next"] = ("Check deal links and recording dates with attribution.py --history before "
                              "interpreting account-level credit.")
    return result


def summarize(data, mode, counts, limit, offset, include_all, review_date=None, private=False):
    result = review(data, review_date, bool(limit), private_ids=private)
    out = {k: result[k] for k in ("owner", "as_of", "currency", "population", "issues", "next", "state",
                                  "review_date", "valid_through", "differences", "timing") if k in result}
    out.update(mode=mode, boundary=CARD["protect"])
    if counts:
        out["csv"] = counts
    if result["population"] != "CHECKED":
        return out
    out.update(coverage_basis=result["coverage_basis"], checked=result["total"], held=result["held"],
               reviewable=result["reviewable"], verify=CARD["verify"],
               metrics={k: result["metrics"][k] for k in CARD["metrics"]})
    if limit:
        rows = [r for r in result["records"] if include_all or r["issues"]]
        page = rows[offset:offset + limit]
        out["records" if include_all else "exceptions"] = page
        out["next_offset"] = offset + limit if offset + limit < len(rows) else None
        out["page"] = dict(total=len(rows), offset=offset, returned=len(page), has_more=out["next_offset"] is not None,
                           complete=offset == 0 and len(page) == len(rows), held=sum(bool(r["issues"]) for r in page))
    return out


def detail_main():
    cli = Parser(description=__doc__, allow_abbrev=False)
    source = cli.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("input", nargs="?")
    cli.add_argument("--aggregate", action="store_true", help="Omit all row-level results")
    cli.add_argument("--private", action="store_true", help="Include complete ID lists for roster discrepancies")
    cli.add_argument("--review-date", help="Intended review date (YYYY-MM-DD), defaults to the packet cutoff")
    mode = "local"
    try:
        args = cli.parse_args()
        mode = "synthetic" if args.demo else "local"
        data = core.read(BASE / "examples/input.json" if args.demo else args.input, "input")
        require(not (args.aggregate and args.private), "ARGUMENTS")
        result = review(data, args.review_date, not args.aggregate, private_ids=args.private)
    except InputError as exc:
        result = dict(state="INVALID", error=exc.detail)
    except (OSError, csv.Error, ValueError, TypeError, KeyError, RecursionError, ArithmeticError, IndexError):
        result = dict(state="INVALID", error={"code": "CHECK_INPUT_CONTRACT"})
    result.update(schema="revenue-check/1", skill=CARD["skill"], authority="none", external_actions=0)
    print(json.dumps(dict(version="gtm.review/1", mode=mode, authority="none", result=result),
                     indent=2, sort_keys=True, allow_nan=False))
    return CODES[result["state"]]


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
    cli.add_argument("--private", action="store_true", help="Include complete ID lists for roster discrepancies")
    cli.add_argument("--review-date", help="Intended review date (YYYY-MM-DD), defaults to the packet cutoff")
    args = cli.parse_args()
    require(args.review_date is None or args.input or args.csv or args.demo, "ARGUMENTS")
    limit = args.exceptions if args.records is None else args.records
    require(all(v != "" for v in (args.csv, args.register, args.input, args.roster))
            and (not args.table or args.csv or args.headers) and (args.register is None or args.csv)
            and (not args.roster or args.register)
            and (not args.offset or limit) and args.offset >= 0 and
            (limit is None or 1 <= limit <= 100 and (args.csv or args.input or args.demo)),
            "ARGUMENTS", action="Use --help for supported combinations.")
    if args.plan:
        return core.plan()
    if args.init is not None:
        return core.initialize(args.init)
    if args.headers:
        return core.inspect(core.bindings(args.table))
    counts = None
    if args.csv:
        packet, counts = project(args)
        if args.register is None:
            return dict(state="UNVERIFIED", mode="local", owner=engine.OWNER, csv=counts,
                        issues={"MISSING_REGISTER": 1},
                        next="Ask the source steward for a separate roster covering this cut. No decision was computed.")
        packet["control"] = core.control(args.register, args.roster)
    elif args.input or args.demo:
        packet = core.read(BASE / "examples" / "input.json" if args.demo else args.input, "input")
    else:
        return core.describe()
    return summarize(packet, "synthetic" if args.demo else "local", counts, limit, args.offset, args.records is not None,
                     args.review_date, args.private)


if __name__ == "__main__":
    try:
        report = main()
    except InputError as exc:
        report = dict(state="INVALID", error=exc.detail)
    except (OSError, csv.Error, ValueError, TypeError, KeyError, RecursionError, ArithmeticError, IndexError):
        report = dict(state="INVALID", error={"code": "CHECK_INPUT_CONTRACT"})
    if "state" in report:
        report.update(schema="agent-review/1", skill=CARD["skill"], authority="none", external_actions=0)
    if "--brief" in sys.argv[1:]:
        print(core.brief(report))
        if "review_date" in report:
            print(f'Review {report["review_date"]}. Register valid through {report["valid_through"]}.')
    else:
        print(json.dumps(report, ensure_ascii=True, allow_nan=False, indent=2))
    sys.exit(CODES[report["state"]] if "state" in report else 0)
