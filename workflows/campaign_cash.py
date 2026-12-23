"""Reconcile campaign credit to deals and applied cash using only reviewed local inputs."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import book
from library import ROOT, evaluate, plain, rt

EXAMPLES = Path(__file__).resolve().parent / "examples"
PATHS = rt.load(ROOT / "schemas/campaign-paths.schema.json")
REGISTER = rt.load(ROOT / "schemas/campaign-register.schema.json")
MODELS = ("first", "equal", "last")
CLOCKS = ("captured", "restated")
AMOUNTS = ("won_minor", "billed_minor", "applied_minor", "open_minor", "held_won_minor")
PAIR_LIMIT = 100_000


def admit(ledger, marketing, register):
    """The steward owns membership, event eligibility, dates and campaign amounts."""
    rt.require(register["complete"] and register["source"].casefold() != register["reference"].casefold(),
               "REGISTER_REQUIRED")
    rt.require(all(ledger[k] == marketing[k] == register[k] for k in ("scope", "currency", "as_of"))
               and register["valid_through"] >= ledger["as_of"], "STALE_OR_DIFFERENT_SCOPE")
    tables = marketing["tables"]
    for name, ref, key in (("opportunities", "openings", "deal"), ("touches", "permissions", "touch"),
                           ("campaigns", "budgets", "campaign")):
        expected = rt.index(register[ref], key)
        actual = rt.index(tables[name])
        rt.require(expected.keys() == actual.keys(), "REGISTER_POPULATION")
        rt.require(all({key: row["id"], **{k: v for k, v in row.items() if k != "id"}} == expected[i]
                       for i, row in actual.items()), "REGISTER_MISMATCH")
    opportunities = rt.index(tables["opportunities"])
    deals = rt.index(ledger["tables"]["deals"])
    orders = rt.index(ledger["tables"]["orders"], "deal")
    rt.require(opportunities.keys() == deals.keys() == orders.keys(), "WIN_COVERAGE")
    accounts = {d["account"] for d in deals.values()}
    campaigns = rt.index(tables["campaigns"])
    for key, row in opportunities.items():
        signed = orders[key]["signed"]
        rt.require(row["account"] == deals[key]["account"] and signed is not None
                   and row["created"] <= signed <= ledger["as_of"], "WIN_LINK")
    for row in tables["touches"]:
        rt.require(row["account"] in accounts and row["campaign"] in campaigns, "TOUCH_LINK")
        rt.require(row["at"] <= row["recorded"] <= ledger["as_of"], "TOUCH_CLOCK")
    touches = rt.group(tables["touches"], "account")
    rt.require(sum(len(touches[d["account"]]) for d in deals.values()) <= PAIR_LIMIT, "SPLIT_COHORT")
    return opportunities, touches, campaigns


def decision(touch, created, days, basis):
    if not touch["eligible"]:
        return "INELIGIBLE"
    if touch["at"] > created:
        return "AFTER_OPEN"
    if rt.days(touch["at"], created) > days:
        return "BEFORE_WINDOW"
    if touch["recorded"] > created:
        return "LATE_EXCLUDED" if basis == "captured" else "LATE_INCLUDED"
    return "INCLUDED"


def candidates(kept):
    """Repeated touches give a campaign one seat. Split same-day ties rather than guessing order."""
    if not kept:
        return {k: [] for k in MODELS}
    days = [r["at"] for r in kept]
    def on(day=None):
        return sorted({r["campaign"] for r in kept if day is None or r["at"] == day})
    return dict(first=on(min(days)), equal=on(), last=on(max(days)))


def split(row, labels, held):
    if not labels:
        return {}
    weights = dict.fromkeys(labels, 1)
    pieces = {key: rt.allocate(row[key], weights) for key in ("won_minor", "billed_minor", "applied_minor")}
    result = {}
    for label in labels:
        part = {k: values[label] for k, values in pieces.items()}
        part["held_won_minor"] = part["won_minor"] if held else 0
        # Use the same order for assigning cents to the bill and its payments.
        part["open_minor"] = part["billed_minor"] - part["applied_minor"]
        rt.require(part["open_minor"] >= 0, "ROUNDING")
        result[label] = part
    return result


def standalone(ledger, marketing, register, openings, lines):
    """Cross-check equal won credit as of the reporting date using the standalone skill."""
    money = ("scope", "as_of", "currency")
    path = marketing["tables"]
    data = {k: ledger[k] for k in money}
    ctrl = {k: register[k] for k in (*money, "source", "reference", "valid_through", "complete")}
    ctrl["expected_ids"] = dict(opportunities=[o["deal"] for o in register["openings"]],
                                touches=[e["touch"] for e in register["permissions"]])
    data.update(schema="gtm-campaign-attribution/1", control=ctrl,
                parameters={"lookback_days": register["lookback_days"]},
                tables=dict(opportunities=[dict(o, amount=lines[k]["won_minor"]) for k, o in openings.items()],
                            touches=[{k: v for k, v in r.items() if k != "recorded"} for r in path["touches"]]))
    result = evaluate("gtm-campaign-attribution", data)
    rt.require(result["population"] == "CHECKED" and result["metrics"]["residual_minor"] == 0,
               "ATTRIBUTION_CHECK")
    return {r["id"]: r["values"]["campaign_minor"] for r in result["records"]}


def payment_path(t, order):
    installments = {s["id"] for s in t["schedule"] if s["order"] == order}
    postings = [p for p in t["postings"] if p["schedule"] in installments]
    invoices = {p["id"] for p in postings if p["kind"] == "invoice"}
    payments = [a for a in t["allocations"] if a["invoice"] in invoices]
    by_id = lambda r: r["id"]
    return dict(schedule=sorted(installments),
                postings=[dict(posting=p["id"], schedule=p["schedule"], kind=p["kind"],
                               invoice=p["invoice"] or p["id"], amount_minor=p["amount"])
                          for p in sorted(postings, key=by_id)],
                applications=[dict(receipt=r["receipt"], invoice=r["invoice"], amount_minor=r["amount"])
                              for r in sorted(payments, key=by_id)])


def calculate(ledger, control, marketing, register, basis):
    result = book.review(ledger, control, view="deals")
    rt.require(result["population"] == "CHECKED", "BOOK_UNVERIFIED")
    openings, touches, catalog = admit(ledger, marketing, register)
    lines = rt.index(result["view"]["deals"], "deal")
    rt.require(lines.keys() == openings.keys(), "WIN_COVERAGE")
    controls = standalone(ledger, marketing, register, openings, lines)
    rt.require(controls.keys() == lines.keys(), "ATTRIBUTION_COVERAGE")
    accounts = rt.index(result["accounts"], "account")
    models = {name: {k: Counter() for k in sorted(catalog)} for name in MODELS}
    facts, missing, dispositions = {}, Counter(), Counter()
    claimed = 0
    window = register["lookback_days"]
    for key in sorted(lines):
        row = lines[key]
        account = accounts[row["account"]]
        held = account["state"] == "HOLD"
        created = openings[key]["created"]
        events = sorted(touches[row["account"]], key=lambda r: (r["at"], r["id"]))
        classified = [{**e, "decision": decision(e, created, window, basis)} for e in events]
        dispositions.update(e["decision"] for e in classified)
        kept = [e for e in classified if e["decision"] in ("INCLUDED", "LATE_INCLUDED")]
        labels = candidates(kept)
        as_of = sorted({e["campaign"] for e in classified
                        if e["decision"] in ("INCLUDED", "LATE_INCLUDED", "LATE_EXCLUDED")})
        check = split(row, as_of, held)
        rt.require({k: v["won_minor"] for k, v in check.items()} == controls[key], "ATTRIBUTION_MISMATCH")
        amounts = {k: row[k] for k in AMOUNTS if k != "held_won_minor"}
        amounts["held_won_minor"] = row["won_minor"] if held else 0
        claimed += len(labels["equal"]) * row["won_minor"]
        if not kept:
            missing.update(amounts)
        allocations = {}
        for model in MODELS:
            allocations[model] = split(row, labels[model], held)
            for name, part in allocations[model].items():
                models[model][name].update(part)
        facts[key] = dict(deal=key, account=row["account"], order=row["order_id"], created=created,
                          book_state=account["state"], book_owner=account["owner"], amounts=amounts,
                          events=classified, eligible=labels["equal"], allocations=allocations)
    m = result["metrics"]
    for totals in models.values():
        rt.require(all(sum(v[f] for v in totals.values()) + missing[f] == m[f] for f in AMOUNTS),
                   "CREDIT_RESIDUAL")
    movements = {}
    for field in ("won_minor", "applied_minor"):
        first, last = models["first"], models["last"]
        distance = sum(abs(first[k][field] - last[k][field]) for k in catalog)
        rt.require(distance % 2 == 0, "MOVEMENT_RESIDUAL")
        movements[field] = distance // 2
    summary = {k: m[k] for k in (*AMOUNTS, "received_minor", "unapplied_minor")}
    summary.update(wins=len(lines), unattributed_wins=sum(not v["eligible"] for v in facts.values()),
                   attributed_won_minor=m["won_minor"] - missing["won_minor"],
                   full_credit_claims_minor=claimed,
                   duplicated_won_minor=claimed - (m["won_minor"] - missing["won_minor"]),
                   unknown_spend=sum(c["spend_minor"] is None for c in catalog.values()))
    return facts, models, catalog, summary, {k: missing[k] for k in AMOUNTS}, movements, dict(dispositions)


def review(ledger, control, marketing, register, *, basis="captured", model="equal",
           aggregate=False, deal=None, compare=False):
    if model not in MODELS or basis not in CLOCKS or (aggregate and deal is not None):
        raise ValueError("Selection")
    rt.validate(marketing, PATHS)
    rt.validate(register, REGISTER)
    head = dict(schema="campaign-cash/1", model=model, basis=basis, authority="none", external_actions=0)
    try:
        facts, models, catalog, totals, missing, moves, decisions = calculate(ledger, control, marketing, register, basis)
    except rt.Hold as exc:
        return dict(head, population="UNVERIFIED", state="HOLD", reason=str(exc),
                    next="Reconcile the source registers, cut, eligibility and win keys before allocating credit.")
    reasons = []
    if totals["held_won_minor"] or any(f["book_state"] == "HOLD" for f in facts.values()):
        reasons.append("ACCOUNT_REVIEW")
    if totals["unattributed_wins"]:
        reasons.append("UNATTRIBUTED")
    output = dict(head, population="CHECKED", state="HOLD" if reasons else "REVIEW", issues=reasons,
                  as_of=ledger["as_of"], currency=ledger["currency"], lookback_days=register["lookback_days"],
                  totals=totals, unattributed=missing, first_to_last_shift=moves,
                  touch_deal_pairs=decisions, equal_credit_at_cut="MATCH")
    if compare and not aggregate:
        output["comparison"] = {k: [models[m][k]["applied_minor"] for m in MODELS] for k in sorted(catalog)}
        return output
    if aggregate:
        return output
    if deal is not None:
        if deal not in facts:
            raise ValueError("Unknown win")
        line = facts[deal]
        payment = payment_path(ledger["tables"], line["order"])
        rt.require(sum(a["amount_minor"] for a in payment["applications"]) == line["amounts"]["applied_minor"],
                   "APPLICATION_DETAIL")
        output["trace"] = {**line, **payment, "selected": line["allocations"][model]}
    else:
        rows = []
        for key, row in models[model].items():
            amounts = {k: row[k] for k in AMOUNTS}
            values = [v[key]["applied_minor"] for v in models.values()]
            rows.append(dict(campaign=key, spend_minor=catalog[key]["spend_minor"], **amounts,
                             lowest_applied_minor=min(values), highest_applied_minor=max(values)))
        output["campaigns"] = rows
    return output


def demo(repairs=()):
    return (book.simulate(repairs), *(rt.load(EXAMPLES / name) for name in
             ("control.json", "campaigns.json", "register.json")))


def brief(report):
    """Present payment credit without requiring operators to decode storage units."""
    if report["population"] != "CHECKED":
        return "UNVERIFIED  " + report["next"]
    def price(value):
        sign = "-" if value < 0 else ""
        prefix = "$" if report["currency"] == "USD" else report["currency"] + " "
        whole, cents = divmod(abs(value), 100)
        return sign + prefix + f"{whole:,}" + (f".{cents:02}" if cents else "")
    total = price(report["totals"]["applied_minor"])
    shifted = price(report["first_to_last_shift"]["applied_minor"])
    missing = price(report["unattributed"]["applied_minor"])
    lines = [report["state"] + "  " + report["as_of"] + "  " + report["basis"],
             f"Customers paid {total} against invoices. Changing the attribution rule moves {shifted} between campaigns.",
             f"{missing} has no eligible campaign under this evidence cutoff."]
    if "comparison" in report:
        lines.append("Campaign                 First       Equal        Last      Change")
        for campaign, values in report["comparison"].items():
            lines.append(f"{campaign:<18}" + "".join(f"{price(v):>12}" for v in [*values, values[-1]-values[0]]))
    if "ACCOUNT_REVIEW" in report["issues"]:
        lines.append("A payment or account still needs reconciliation. Keep the finance hold open.")
    lines.append("Review late touches and compare incremental margin before changing spend.")
    return "\n".join(lines)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    src = cli.add_mutually_exclusive_group(required=True)
    src.add_argument("--demo", action="store_true", help="Practice on four fictional wins")
    src.add_argument("--book", type=Path, help="Revenue book JSON file or 12-table CSV folder")
    cli.add_argument("--control", type=Path, help="Independent revenue control JSON")
    cli.add_argument("--campaigns", type=Path, help="Campaign paths JSON file or three-table CSV folder")
    cli.add_argument("--register", type=Path, help="Independent campaign register JSON")
    cli.add_argument("--simulate", choices=book.REPAIRS, nargs="+", help="Practice book corrections on --demo")
    cli.add_argument("--basis", choices=CLOCKS, default="captured", help="Evidence at opening or updated through the report")
    cli.add_argument("--model", choices=MODELS, default="equal", help="Credit by first day, distinct campaigns or last day")
    view = cli.add_mutually_exclusive_group()
    view.add_argument("--deal", help="Show the touch decisions and payment path for one win")
    view.add_argument("--aggregate", action="store_true", help="Suppress all campaign, account and deal identifiers")
    cli.add_argument("--brief", action="store_true", help="Compare credited payments in business units")
    opt = cli.parse_args()
    if opt.brief and (opt.deal or opt.model != "equal"):
        cli.error("Use --brief by itself to compare all three models.")
    extra = (opt.control, opt.campaigns, opt.register)
    if (opt.demo and any(extra)) or (opt.book and (not all(extra) or opt.simulate)):
        cli.error("Choose the demo or supply a book, control, campaigns and register together")
    try:
        if opt.demo:
            args = demo(opt.simulate or [])
        else:
            from tabular import read_export
            def source(path, schema):
                return read_export(path, schema) if path.is_dir() else rt.load(plain(path))
            args = (source(opt.book, book.BOOK), rt.load(plain(opt.control)),
                    source(opt.campaigns, PATHS), rt.load(plain(opt.register)))
        output = review(*args, basis=opt.basis, model=opt.model, aggregate=opt.aggregate, deal=opt.deal, compare=opt.brief)
        output["mode"] = "synthetic" if opt.demo else "local"
        if opt.simulate:
            output["simulated"] = sorted(opt.simulate)
        if opt.brief:
            print(("Fictional example\n" if opt.demo else "") + brief(output))
            raise SystemExit(4 if output["population"] != "CHECKED" else 3 if output["state"] == "HOLD" else 0)
        print(json.dumps(output, indent=2, sort_keys=True, allow_nan=False))
    except (csv.Error, KeyError, OSError, ValueError, RecursionError, OverflowError, TypeError, sqlite3.Error):
        cli.error("Check the four sources, their contracts and the requested deal")


if __name__ == "__main__":
    main()
