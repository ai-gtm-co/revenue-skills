"""Reconcile two local CRM snapshots. A missing row is never evidence of a sale."""
from collections import Counter
from datetime import date

import lifecycle
from call_review import mapping_for
from standup import usable
from ops_io import Stop, decode, digest, read, require, write
from ops_map import pipeline_source, transform, units


def register(cmd, local_path):
    p = cmd("week", "Explain open pipeline changes between two exports, in native currencies.")
    p.add_argument("before", type=local_path)
    p.add_argument("after", type=local_path)
    p.add_argument("--from-date", required=True)
    p.add_argument("--as-of", required=True)
    p.add_argument("--before-plan", type=local_path)
    p.add_argument("--plan", type=local_path, help="Reviewed current pipeline-review map.")
    p.add_argument("--rules", type=local_path, help="Optional opening and current lists of included open stages.")
    p.add_argument("--out", type=local_path, help="New private JSON with source rows and matched changes.")


def snapshot(path, mapping):
    data = read(path)
    plan_bytes = read(mapping) if mapping else None
    plan = decode(plan_bytes) if mapping else None
    require(not mapping or isinstance(plan, dict), "Supply an export-map/1 object.")
    headers, rows, layout, fields, flags = pipeline_source(data, plan)
    _, positions, _, _ = mapping_for(headers, fields, plan)
    require("deal_id" in positions, "Supply a stable, unmodified ID column.")
    records = {}
    for n, row in enumerate(rows, layout.get("header_row", 1) + 1):
        values = {}
        for name, spec in fields.items():
            cell = row[positions[name]] if name in positions else spec.get("constant", "")
            try:
                values[name] = transform(cell, spec, layout)
            except (ValueError, ArithmeticError, OverflowError, KeyError):
                raise Stop(f"Check row {n}, {name} and its format in the pipeline-review plan.") from None
        ref = values.pop("deal_id")
        require(usable(ref) and ref.strip() == ref and ref not in records,
                f"Resolve blank, padded or repeated ID at row {n} before comparing.")
        evidence = lifecycle.evidence(row, flags)
        status, reason = lifecycle.classify(dict(values, **evidence), plan.get("lifecycle") if plan else None)
        require(status != "unresolved", f"Resolve {reason} at row {n} with the source owner.")
        unit, amount = values["currency"], values["amount_minor"]
        require(not unit or (unit not in {"XXX", "XTS", "UNK", "NAN"} and unit.isupper()
                             and units(unit, fields["amount_minor"]["format"])), f"Check currency scale at row {n}.")
        require(not amount or (amount.isascii() and amount.isdigit() and len(amount) <= 18),
                f"Check minor units at row {n}.")
        if values["close_date"]:
            require(date.fromisoformat(values["close_date"]).isoformat() == values["close_date"],
                    f"Verify the close date at row {n}.")
        if not usable(values["owner"]) or values["owner"] != values["owner"].strip():
            values["owner"] = ""
        records[ref] = dict(values, outcome=status, finished=status != "open", row=n)
    return records, digest(data), digest(plan_bytes) if mapping else None


def events(a, b):
    if not a:
        return ["first_seen_closed" if b["finished"] else "entered"]
    if not b:
        return ["absent_closed" if a["finished"] else "absent"]
    if a["finished"] or b["finished"]:
        if not b["finished"]:
            return ["reopened"]
        if not a["finished"]:
            return [b["outcome"]]
        return ["terminal_revision"] if a["outcome"] != b["outcome"] else []
    changes = []
    if a["owner"] != b["owner"]:
        changes.append("transfer" if a["owner"] and b["owner"] else "ownership_gap")
    if a["stage"] != b["stage"]:
        changes.append("stage_change")
    if a["currency"] != b["currency"]:
        changes.append("currency_change" if a["currency"] and b["currency"] else "currency_gap")
    elif a["currency"] and a["amount_minor"] and b["amount_minor"] and int(a["amount_minor"]) != int(b["amount_minor"]):
        changes.append("amount_change")
    if a["close_date"] and b["close_date"] and a["close_date"] != b["close_date"]:
        changes.append("slipped" if a["close_date"] < b["close_date"] else "pulled_in")
    return changes


def definition_effect(old, new, rules):
    require(set(rules) == {"opening", "current"} and all(
        isinstance(x, list) and all(isinstance(s, str) and s.strip() for s in x) and len(set(x)) == len(x)
        for x in rules.values()), "List exact open stages for opening and current.")
    require(all(r["stage"] for group in (old, new) for r in group.values() if not r["finished"]),
            "Stage rules require named stages.")
    def counted(rows, labels):
        result = Counter()
        for row in rows.values():
            if not row["finished"] and row["stage"] in labels:
                result[row["currency"]] += int(row["amount_minor"])
        return result
    first = counted(old, set(rules["opening"]))
    constant = counted(new, set(rules["opening"]))
    last = counted(new, set(rules["current"]))
    return {c: dict(same_rule_change=constant[c]-first[c], rule_effect=last[c]-constant[c],
                    headline=last[c]-first[c]) for c in sorted(first.keys() | constant.keys() | last.keys())}


def week(args):
    from audience import bridge, cash, priced
    first, last = date.fromisoformat(args.from_date), date.fromisoformat(args.as_of)
    require(first < last and first.isoformat() == args.from_date and last.isoformat() == args.as_of,
            "Supply increasing cut dates in YYYY-MM-DD form.")
    require(not args.out or args.out.suffix.lower() == ".json", "Choose a new private JSON file.")
    old, previous, before_plan = snapshot(args.before, args.before_plan)
    new, current, current_plan = snapshot(args.after, args.plan)
    changes, counts = [], Counter()
    for ref in sorted(old.keys() | new.keys()):
        a, b = old.get(ref), new.get(ref)
        facts = events(a, b)
        if facts:
            changes.append(dict(id=ref, events=facts, before=a, after=b))
            counts.update(facts)
    opens = [r for group in (old, new) for r in group.values() if not r["finished"]]
    missing = {key: sum(not r[key].strip() for r in opens) for key in ("owner", "close_date")}
    missing["price"] = sum(not priced(r) for r in opens)
    gaps = any(missing.values()) or counts["absent"] or counts["absent_closed"]
    result = dict(schema="pipeline-week/1", state="UNVERIFIED" if gaps else "HOLD" if changes else "REVIEW",
                  authority="none", population="UNVERIFIED", from_date=args.from_date, as_of=args.as_of,
                  before_sha256=previous, input_sha256=current, counts=dict(counts),
                  before_plan_sha256=before_plan, plan_sha256=current_plan,
                  coverage=dict(before=len(old), after=len(new), matched=len(old.keys() & new.keys()),
                                open_observations=len(opens), missing=missing),
                  basis="Observed open face value only. No booking inference. Source completeness and cut dates unverified.",
                  next="Check disappearances and source scope before using movements. Verify wins against billing.")
    if not missing["price"]:
        buckets = bridge(old, new)
        result["bridge_minor"] = {c: dict(sorted(buckets[c].items())) for c in sorted(buckets)}
        result["brief"] = [f"{cash(c, buckets[c]['opening'])} to {cash(c, buckets[c]['ending'])} "
                           f"(change {cash(c, buckets[c]['ending'] - buckets[c]['opening'])})"
                           for c in sorted(buckets)]
        if args.rules:
            rules = read(args.rules)
            result["rules_sha256"] = digest(rules)
            result["stage_effect_minor"] = definition_effect(old, new, decode(rules))
    else:
        result["next"] = "Money and rule effects withheld. Supply missing open amounts and currencies for both cuts."
    if args.out:
        write(args.out, dict(result, changes=changes))
    return result
