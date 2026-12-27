"""Compare campaign credit on the same opportunities, with optional applied payments."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent
from agent import core, require, rt

RULES = ("first", "equal", "last")


def amount(text):
    require(re.fullmatch(r"(?:0|[1-9][0-9]{0,10})(?:\.[0-9]{1,2})?", text), "USE_DECIMAL_AMOUNT")
    return int(Decimal(text) * 100)


def extra(source, fields, expected, private):
    headers, rows = core.source(source, "supplement")
    require(headers == fields.split(), "SUPPLEMENT_COLUMNS", expected=fields)
    result, ids = {}, []
    for n, row in enumerate(rows, 1):
        require(n <= 5000 and len(row) == len(headers) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", row[0]),
                "SUPPLEMENT_KEY_OR_WIDTH", record=n)
        ids.append(row[0])
        result[row[0]] = row[1:]
    require(len(ids) == len(result) and result.keys() == expected, "INCOMPLETE_SUPPLEMENT",
            differences=agent.differences(ids, expected, private), key=headers[0])
    return result


def analyze(data, args):
    check = agent.summarize(data, "synthetic" if args.demo else "local", None, None, 0, False,
                            args.review_date, args.private)
    if check["population"] != "CHECKED":
        check.pop("timing", None)
        return check
    deals = {r["id"]: r for r in data["tables"]["opportunities"]}
    touches = {r["id"]: r for r in data["tables"]["touches"]}
    limit = data["parameters"]["lookback_days"]
    unit, cut = data["currency"], data["as_of"]
    cash, links, dates = {}, {}, {}
    if args.applied:
        book = extra(args.applied, "opportunity currency as_of applied", deals.keys(), args.private)
        for deal, (currency, at, value) in book.items():
            require((currency, at) == (unit, cut), "MIXED_PAYMENT_CUT")
            cash[deal] = amount(value)
        require(sum(cash.values()) == amount(args.applied_total), "PAYMENT_TOTAL_MISMATCH")
    if args.history:
        history = extra(args.history, "touch recorded opportunity", touches.keys(), args.private)
        for key, (recorded, target) in history.items():
            touch = touches[key]
            require(date.fromisoformat(recorded).isoformat() == recorded and touch["at"] <= recorded <= cut,
                    "RECORDING_DATE")
            require(not target or (target in deals and deals[target]["account"] == touch["account"]),
                    "CHECK_DEAL_LINK")
            links[key], dates[key] = target, recorded
    grouped = defaultdict(list)
    for row in touches.values():
        grouped[row["account"]].append(row)
    by_model = {k: Counter() for k in RULES}
    missing, total, audit, reasons, reused = 0, 0, [], Counter(), Counter()
    inspected = 0
    for ident, deal in sorted(deals.items()):
        value = cash[ident] if args.applied else deal["amount"]
        total += value
        eligible, excluded = [], Counter()
        for t in grouped[deal["account"]]:
            inspected += 1
            require(inspected <= 250000, "NARROW_APPROVED_SCOPE")
            key = t["id"]
            if links.get(key) and links[key] != ident:
                why = "other_deal"
            elif not t["eligible"]:
                why = "ineligible"
            elif t["at"] > deal["created"]:
                why = "after_opening"
            elif rt.days(t["at"], deal["created"]) > limit:
                why = "outside_window"
            elif dates.get(key, "") > deal["created"] and not args.restated:
                why = "recorded_late"
            else:
                eligible.append(t)
                reused[key] += 1
                continue
            excluded[why] += 1
            reasons[why] += 1
        if not eligible:
            missing += value
        days = [t["at"] for t in eligible]
        allocation = {}
        for model in RULES:
            boundary = None if not days or model == "equal" else min(days) if model == "first" else max(days)
            keys = sorted({t["campaign"] for t in eligible if not boundary or t["at"] == boundary})
            share = rt.allocate(value, dict.fromkeys(keys, 1)) if keys else {}
            by_model[model].update(share)
            allocation[model] = share
        audit.append(dict(id=ident, amount_minor=value, eligible_touches=[t["id"] for t in eligible],
                          excluded=dict(excluded), allocations=allocation))
    require(all(sum(v.values()) + missing == total for v in by_model.values()), "RECONCILIATION")
    campaigns = sorted(by_model["equal"])
    changes = {k: by_model["last"][k] - by_model["first"][k] for k in campaigns}
    moved = sum(x for x in changes.values() if x > 0)
    require(sum(changes.values()) == 0, "TRANSFER_TOTAL")
    unlinked = sum(not r["eligible_touches"] for r in audit)
    repeat = sum(n > 1 for n in reused.values())
    basis = "applied payments" if args.applied else "opportunity value"
    result = dict(state="HOLD" if unlinked or repeat else "REVIEW", currency=unit, as_of=cut, basis=basis,
                  population="CHECKED", review_date=check["review_date"], valid_through=check["valid_through"],
                  timing=("restated" if args.restated else "known at opening") if args.history else "event dates only",
                  opportunities=len(audit), unattributed_deals=unlinked, multi_deal_touches=repeat,
                  excluded_pairs=dict(reasons), total_minor=total, unattributed_minor=missing, shifted_minor=moved,
                  next="Verify missing or shared links with marketing operations. Credit does not measure lift."
                  if unlinked or repeat else "Reconcile exposure-period costs and outcomes before interpreting credit.")
    if not args.history:
        result["next"] = "Add --history to check explicit links and what was known at opening. Credit does not measure lift."
    if args.private:
        result["campaigns"] = {k: {**{m: by_model[m][k] for m in RULES}, "change": changes[k]} for k in campaigns}
        result["trace"] = audit
    return result


def brief(result):
    if "total_minor" not in result:
        return result["state"] + "  " + result.get("next", "Check the supplied files and independent control.")
    def display(n):
        return ("-" if n < 0 else "") + result["currency"] + f" {abs(n)//100:,}.{abs(n)%100:02d}"
    rows = [f'{result["state"]}  {result["as_of"]}  {result["timing"]}',
            f'{display(result["total_minor"])} in {result["basis"]} across {result["opportunities"]} opportunities.',
            f'Changing from first to last touch moves {display(result["shifted_minor"])} between campaigns.',
            f'{display(result["unattributed_minor"])} has no qualifying campaign. '
            f'{result["multi_deal_touches"]} touches qualify for more than one deal.']
    for key, amounts in result.get("campaigns", {}).items():
        rows.append(key + "  " + "  ".join(f"{m} {display(amounts[m])}" for m in (*RULES, "change")))
    rows.append(result["next"])
    return "\n".join(rows)


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    source = cli.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input")
    source.add_argument("--csv")
    cli.add_argument("--register")
    cli.add_argument("--roster")
    cli.add_argument("--table", action="append", default=[])
    cli.add_argument("--history", help="Recording dates and optional deal links by touch ID")
    cli.add_argument("--review-date", help="Intended review date, defaults to the packet cutoff")
    cli.add_argument("--restated", action="store_true")
    cli.add_argument("--applied", help="Net applied payments per opportunity")
    cli.add_argument("--applied-total", help="Independent finance total, in major units")
    cli.add_argument("--private", action="store_true", help="Include campaign names and private deal evidence")
    cli.add_argument("--json", action="store_true")
    args = cli.parse_args()
    try:
        require(all(v != "" for v in (args.history, args.applied, args.applied_total, args.roster, args.register))
                and bool(args.applied) == bool(args.applied_total) and (not args.restated or args.history)
                and (args.csv or not (args.register or args.roster or args.table))
                and not (args.demo and (args.history or args.applied)), "ARGUMENTS")
        if args.csv:
            require(args.register, "REQUIRE_INDEPENDENT_CONTROL")
            data, _ = agent.project(args)
            data["control"] = core.control(args.register, args.roster)
        else:
            data = core.read(agent.BASE / "examples/input.json" if args.demo else args.input, "input")
        result = analyze(data, args)
    except agent.InputError as err:
        result = dict(state="INVALID", error=err.detail)
    except (OSError, csv.Error, ValueError, TypeError, KeyError, RecursionError, ArithmeticError, IndexError):
        result = dict(state="INVALID", error={"code": "CHECK_INPUT_CONTRACT"})
    result.update(schema="campaign-comparison/1", skill="gtm-campaign-attribution", mode="synthetic" if args.demo else "local",
                  external_actions=0, authority="none")
    print(json.dumps(result, indent=2) if args.json else ("Fictional example\n" if args.demo else "") + brief(result))
    return agent.CODES[result["state"]]


if __name__ == "__main__":
    raise SystemExit(main())
