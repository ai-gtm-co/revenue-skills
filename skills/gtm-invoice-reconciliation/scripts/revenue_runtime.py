"""Offline revenue review runtime. Only the project-owned input schema is interpreted."""
from collections import Counter, defaultdict
from datetime import date, timedelta
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

LIMIT = 4 * 1024 * 1024


class Hold(ValueError):
    """The structure is readable, but the population or a required join is unverified."""


def require(ok, code):
    if not ok:
        raise Hold(code)


def pairs(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("duplicate key")
    return result


def invalid(_):
    raise ValueError("unsupported number")


def load(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > LIMIT:
        raise ValueError("input file")
    with path.open("rb") as source:
        raw = source.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("size")
    return json.loads(raw.decode("utf8"), object_pairs_hook=pairs, parse_float=invalid, parse_constant=invalid)


def day(text):
    return date.fromisoformat(text)


def days(first, last):
    return (day(last) - day(first)).days


def bps(part, base):
    """Full basis points, truncated toward zero. Preserve an undefined denominator."""
    if not base:
        return None
    return (1 if part * base >= 0 else -1) * (abs(part) * 10000 // abs(base))


def rounded(numerator, denominator):
    """Round signed ratios to the nearest integer, half away from zero."""
    require(denominator > 0, "DENOMINATOR")
    return (1 if numerator >= 0 else -1) * ((abs(numerator) * 2 + denominator) // (denominator * 2))


def allocate(total, weights):
    """Exact integer allocation by largest remainder, with stable ID ties."""
    require(total >= 0 and weights and min(weights.values()) >= 0 and sum(weights.values()) > 0, "WEIGHTS")
    denominator = sum(weights.values())
    result = {k: total * w // denominator for k, w in weights.items()}
    order = sorted(weights, key=lambda k: (-(total * weights[k] % denominator), k))
    for key in order[:total - sum(result.values())]:
        result[key] += 1
    require(sum(result.values()) == total, "ALLOCATION")
    return result


def validate(value, rule, path="input"):
    """Validate the closed subset emitted by the accompanying JSON Schemas."""
    kind = rule["type"]
    if isinstance(kind, list):
        if value is None and "null" in kind:
            return
        kind = kind[0]
    if type(value) is not {"object": dict, "array": list, "integer": int, "string": str, "boolean": bool}[kind]:
        raise ValueError(path)
    if "const" in rule and value != rule["const"] or "enum" in rule and value not in rule["enum"]:
        raise ValueError(path)
    if kind == "object":
        if value.keys() != rule["properties"].keys():
            raise ValueError(path)
        for field, child in rule["properties"].items():
            validate(value[field], child, path + "." + field)
    elif kind == "array":
        if not rule.get("minItems", 0) <= len(value) <= rule["maxItems"]:
            raise ValueError(path)
        for i, item in enumerate(value):
            validate(item, rule["items"], path + "[" + str(i) + "]")
        if rule.get("uniqueItems") and len(set(value)) != len(value):
            raise ValueError(path)
    elif kind == "integer":
        if not rule["minimum"] <= value <= rule["maximum"]:
            raise ValueError(path)
    elif kind == "string":
        if "pattern" in rule and not re.fullmatch(rule["pattern"], value, re.ASCII):
            raise ValueError(path)
        if rule.get("format") == "date":
            try:
                if day(value).isoformat() != value:
                    raise ValueError(path)
            except ValueError:
                raise ValueError(path) from None


def index(rows, field="id"):
    records = {r[field]: r for r in rows}
    require(len(records) == len(rows), "DUPLICATE_KEY")
    return records


def group(rows, field, parents=None):
    groups = defaultdict(list)
    for row in rows:
        value = row[field]
        require(parents is None or value in parents, "ORPHAN_REFERENCE")
        groups[value].append(row)
    return groups


def coverage(data):
    ctrl, tables = data["control"], data["tables"]
    require(ctrl["complete"] and ctrl["source"].casefold() != ctrl["reference"].casefold(),
            "INDEPENDENT_CONTROL")
    require((data["scope"], data["as_of"], data["currency"]) ==
            (ctrl["scope"], ctrl["as_of"], ctrl["currency"]), "CONTROL_SCOPE")
    require(ctrl["valid_through"] >= data["as_of"], "CONTROL_EXPIRED")
    for key, rows in tables.items():
        require(set(index(rows)) == set(ctrl["expected_ids"][key]), "POPULATION_MISMATCH")


def finding(key, issues, **values):
    return {"id": key, "issues": sorted(set(issues)), "values": values}


def run(data, schema, evaluate, owner, next_check, *, aggregate=False):
    validate(data, schema)
    head = dict(schema="revenue-check/1", skill=data["schema"].split("/")[0], scope=data["scope"],
                as_of=data["as_of"], currency=data["currency"], owner=owner, authority="none", external_actions=0)
    if aggregate:
        head.pop("scope")
    try:
        coverage(data)
        tables = {k: sorted(rows, key=lambda r: r["id"]) for k, rows in data["tables"].items()}
        rows, metrics = evaluate(tables, data["parameters"], data["as_of"])
        require(rows, "EMPTY_POPULATION")
        index(rows)
        rows.sort(key=lambda r: r["id"])
    except Hold as error:
        return dict(head, state="HOLD", population="UNVERIFIED", total=None, held=None, reviewable=None,
                    issues={str(error): 1}, metrics={},
                    next="Reconcile the source and its independent scope record before using any subset.")
    held = sum(bool(row["issues"]) for row in rows)
    issues = Counter(issue for row in rows for issue in row["issues"])
    result = dict(head, state="HOLD" if held else "REVIEW", population="CHECKED", total=len(rows), held=held,
                  reviewable=len(rows) - held, issues=dict(sorted(issues.items())), metrics=metrics,
                  next=next_check if held else "Review the checked result with " + owner +
                  " and confirm the source is still current before relying on it.")
    result["coverage_basis"] = "Supplied IDs match. Source independence and completeness are unverified."
    if not aggregate:
        result["records"] = rows
    return result


def main(file, evaluate, owner, next_check):
    base = Path(file).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Review one local export without changing the source.")
    select = parser.add_mutually_exclusive_group(required=True)
    select.add_argument("--demo", action="store_true", help="Read the bundled fictional example")
    select.add_argument("input", nargs="?", type=Path)
    parser.add_argument("--aggregate", action="store_true", help="Omit all row-level results")
    args = parser.parse_args()
    try:
        schema = load(base / "references" / "input.schema.json")
        data = load(base / "examples" / "input.json" if args.demo else args.input)
        result = run(data, schema, evaluate, owner, next_check, aggregate=args.aggregate)
        output = dict(version="gtm.review/1", mode="synthetic" if args.demo else "local", authority="none",
                      result=result)
        print(json.dumps(output, indent=2, sort_keys=True, allow_nan=False))
    except (ValueError, OSError, RecursionError, OverflowError, KeyError) as err:
        detail = str(err) if type(err) is ValueError and re.fullmatch(r"input(?:[.a-z_0-9\[\]]+)?", str(err)) else "input"
        parser.error("Review " + detail + " against references/input.schema.json")
