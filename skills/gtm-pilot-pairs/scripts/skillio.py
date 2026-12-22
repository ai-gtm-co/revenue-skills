"""Local input helpers. Standard library only. No file or network writes."""
import argparse
import csv
from datetime import date
from decimal import Decimal
from io import StringIO
import json
from pathlib import Path
import re
import sys


class Input(ValueError):
    pass


def need(ok, message):
    if not ok:
        raise Input(message)


def integer(x, minimum=0, maximum=10**12):
    need(type(x) is int and minimum <= x <= maximum, "Expected integer within limits")
    return x


def token(x):
    need(type(x) is str and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:@-]{0,95}", x),
         "Use short pseudonymous IDs")
    return x


def day(x):
    need(type(x) is str and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", x), "Use YYYY-MM-DD")
    return date.fromisoformat(x)


def money(x):
    need(type(x) is str and re.fullmatch(r"(?:0|[1-9][0-9]{0,10})(?:\.[0-9]{1,2})?", x),
         "Expected a nonnegative amount with up to two fractional digits")
    return int(Decimal(x)*100)


def fields(row, keys):
    need(type(row) is dict and row.keys() == set(keys.split()), "Review required fields")


def unique(values):
    ids = list(values)
    need(len(set(ids)) == len(ids), "Duplicate identifier")
    return ids


def rows(value, limit=10000, minimum=1):
    need(type(value) is list and minimum <= len(value) <= limit, "Unexpected row count")
    return value


def read(path):
    with Path(path).open("rb") as f:
        raw = f.read(16_777_217)
    need(len(raw) <= 16_777_216, "Input over 16 MiB")
    return raw.decode("utf-8-sig")


def load(path):
    def obj(pairs):
        need(len(dict(pairs)) == len(pairs), "Duplicate JSON key")
        return dict(pairs)
    return json.loads(read(path), object_pairs_hook=obj,
                      parse_constant=lambda _: need(False, "Invalid numeric constant"))


def table(path, columns, mapping=None):
    labels = columns.split()
    mapping = load(mapping) if mapping else {k: k for k in labels}
    fields(mapping, columns)
    need(all(type(v) is str and v for v in mapping.values()), "Map column names to exact headers")
    unique(mapping.values())
    data = csv.reader(StringIO(read(path), newline=""), strict=True)
    header = unique(next(data, []))
    need(all(v in header for v in mapping.values()), "Missing CSV header")
    index = {k: header.index(v) for k, v in mapping.items()}
    out = []
    for i, cells in enumerate(data, 2):
        if not cells:
            continue
        need(len(cells) == len(header), f"Check CSV column count on row {i}")
        need(len(out) < 100000, "Split this export into disjoint cohorts")
        out.append({k: cells[j].strip() for k, j in index.items()})
    return out


def command(fn, *inputs, csv_mode=False):
    p = argparse.ArgumentParser()
    p.add_argument("--demo", action="store_true", help="Run the included synthetic input")
    if csv_mode:
        p.add_argument("--map", type=Path, help="JSON map from canonical keys to exact headers")
    p.add_argument("files", nargs="*", type=Path)
    args = p.parse_args()
    paths = args.files
    if args.demo:
        if paths or getattr(args, "map", None):
            p.error("Choose --demo or local files")
        paths = [Path(__file__).resolve().parents[1] / "examples" / x for x in inputs]
    if len(paths) != len(inputs):
        p.error("Supply --demo or " + " ".join(inputs))
    try:
        report = fn(*paths, mapping=args.map) if csv_mode else fn(*(load(x) for x in paths))
        print(json.dumps({"mode": "synthetic" if args.demo else "local", "authority": "none",
                          "result": report}, ensure_ascii=True, allow_nan=False, indent=2))
    except (Input, OSError, KeyError, TypeError, AttributeError, IndexError, ValueError,
            UnicodeError, RecursionError, ArithmeticError, csv.Error) as exc:
        reason = str(exc) if isinstance(exc, Input) else "Invalid input or unreadable local file"
        print(json.dumps({"error":reason}), file=sys.stderr)
        return 2
    return 0
