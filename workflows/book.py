"""Trace won deals into orders, invoicing, cash and customer review. Never post or send."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from library import ROOT, plain, evaluate, rt, skill
from warehouse import links, materialize, cross_check, VIEWS

HERE = Path(__file__).resolve().parent
BOOK = rt.load(ROOT / "schemas/revenue-book.schema.json")
CONTROL = rt.load(ROOT / "schemas/revenue-control.schema.json")
STEPS = ("booking-handoff", "invoice-reconciliation", "collections-aging",
         "onboarding-risk", "expansion-signals")


# Only the fictional data has a reviewed set of alternate rows.
REPAIRS = {
    "order": ("lines",),
    "billing": ("postings", "invoices"),
    "cash": ("allocations",),
    "launch": ("milestones",),
}


def simulate(keys):
    if not set(keys) <= set(REPAIRS) or len(keys) != len(set(keys)):
        raise ValueError("Unknown or repeated practice change")
    data = rt.load(HERE / "examples/book.json")
    corrected = rt.load(HERE / "examples/repaired.json")
    for key in keys:
        for table in REPAIRS[key]:
            data["tables"][table] = corrected["tables"][table]
    return data


def project(book, control, key):
    """The same source rows feed the contract of each standalone check."""
    _, schema = skill("gtm-" + key)
    rules = schema["properties"]
    tables = {}
    for name, definition in rules["tables"]["properties"].items():
        columns = definition["items"]["properties"]
        tables[name] = [{k: row[k] for k in columns} for row in book["tables"][name]]
    selected = {f: control[f] for f in rules["control"]["properties"]}
    selected["expected_ids"] = {name: control["expected_ids"][name] for name in tables}
    packet = dict(schema=rules["schema"]["const"], scope=book["scope"], as_of=book["as_of"],
                  currency=book["currency"], tables=tables, control=selected,
                  parameters={k: book["parameters"][k] for k in rules["parameters"]["properties"]})
    return packet


def owners(t):
    def accounts(name):
        return {row["id"]: row["account"] for row in t[name]}
    return {
        "booking-handoff": accounts("deals"),
        "invoice-reconciliation": accounts("schedule"),
        "collections-aging": {
            **{"invoice." + k: v for k, v in accounts("invoices").items()},
            **{"cash." + k: v for k, v in accounts("receipts").items()}},
        "onboarding-risk": accounts("milestones"),
        "expansion-signals": {a["id"]: a["id"] for a in t["accounts"]},
    }


def queue(t, views, checks, cut):
    by_account = {r["account"]: dict(account=r["account"], amounts={k: v for k, v in r.items() if k != "account"},
                                   findings=[], signal=False) for r in views["accounts"]}
    mapping = owners(t)
    for key in STEPS:
        result = checks[key]
        rt.require({row["id"] for row in result["records"]} == set(mapping[key]), "RESULT_COVERAGE")
        for row in result["records"]:
            account = by_account[mapping[key][row["id"]]]
            if key == "expansion-signals":
                account["signal"] = row["values"]["signal"]
            if row["issues"]:
                account["findings"].append(dict(step=key, record=row["id"], issues=row["issues"]))
        if key == "booking-handoff":
            for order in views["orders"]:
                if order["schedule_gap_minor"]:
                    by_account[order["account"]]["findings"].append(
                        dict(step=key, record=order["order_id"], issues=["SCHEDULE_TOTAL"]))
        if key == "collections-aging":
            for invoice in views["invoices"]:
                if invoice["open_minor"] and not invoice["disputed"] and invoice["due"] < cut:
                    by_account[invoice["account"]]["findings"].append(
                        dict(step=key, record=invoice["invoice_id"], issues=["PAST_DUE"]))
    incomplete = {m["account"] for m in t["milestones"] if not m["done"]}
    for item in by_account.values():
        blocked = bool(item["findings"])
        item["state"] = "HOLD" if blocked else "REVIEW"
        if item["account"] in incomplete:
            item["expansion"] = "ONBOARDING_OPEN"
        elif blocked:
            item["expansion"] = "HELD"
        else:
            item["expansion"] = "REVIEW" if item["signal"] else "NO_SIGNAL"
        if blocked:
            first = item["findings"][0]
            check = checks[first["step"]]
            item["owner"] = check["owner"]
            item["next"] = {
                "SCHEDULE_TOTAL": "Match the full schedule to the signed order before relying on billing.",
                "PAST_DUE": "Reconcile overdue open items and any unposted payments with receivables operations.",
            }.get(first["issues"][0], check["next"])
        elif item["expansion"] == "ONBOARDING_OPEN":
            item.update(owner=checks["onboarding-risk"]["owner"], next="Verify the remaining onboarding milestones.")
        elif item["expansion"] == "REVIEW":
            item.update(owner=checks["expansion-signals"]["owner"],
                        next="Confirm the usage basis, service history and account context in an internal review.")
        else:
            item.update(owner="customer operations", next="Keep the current review date and recheck the next usage window.")
    return list(by_account.values())


def review(book, control, *, aggregate=False, view=None):
    rt.validate(book, BOOK)
    rt.validate(control, CONTROL)
    if view and (aggregate or view not in VIEWS):
        raise ValueError("View requires detail")
    head = dict(schema="revenue-review/1", as_of=book["as_of"], currency=book["currency"],
                authority="none", external_actions=0)
    try:
        rt.coverage({**book, "control": control})
        t = book["tables"]
        links(t, control)
        checks = {}
        for key in STEPS:
            result = evaluate("gtm-" + key, project(book, control, key))
            if result["population"] != "CHECKED":
                raise rt.Hold(next(iter(result["issues"])))
            checks[key] = result
        views = materialize(t)
        amounts = cross_check(views, checks)
        accounts = queue(t, views, checks, book["as_of"])
    except (rt.Hold, sqlite3.IntegrityError) as exc:
        reason = str(exc) if isinstance(exc, rt.Hold) else "RELATIONAL_CONSTRAINT"
        return dict(head, state="HOLD", population="UNVERIFIED", reason=reason,
                    next="Reconcile the source population, contract keys and dates before using any subset.")
    held = sum(a["state"] == "HOLD" for a in accounts)
    issues = Counter(code for a in accounts for f in a["findings"] for code in f["issues"])
    eligible = [a for a in accounts if a["expansion"] == "REVIEW"]
    metrics = dict(accounts=len(accounts), held=held, reviewable=len(accounts) - held,
                   expansion_signals=sum(a["signal"] for a in accounts), expansion_reviews=len(eligible),
                   held_won_minor=sum(a["amounts"]["won_minor"] for a in accounts if a["state"] == "HOLD"),
                   **amounts)
    data = dict(head, state="HOLD" if held else "REVIEW", population="CHECKED", metrics=metrics,
                issues=dict(sorted(issues.items())), checks={key: {k: r[k] for k in
                    ("state", "owner", "held", "total", "issues", "metrics")} for key, r in checks.items()})
    if not aggregate:
        data.update(scope=book["scope"], accounts=accounts)
        if view:
            data["view"] = {view: views[view]}
    return data


def compare(before, after, control, *, aggregate=False):
    """Compare corrections to the same frozen book. Suppress both sides on a bad join."""
    left, right = [review(x, control) for x in (before, after)]
    head = dict(schema="revenue-diff/1", authority="none", external_actions=0)
    if any(r["population"] != "CHECKED" for r in (left, right)) or before["parameters"] != after["parameters"]:
        return dict(head, population="UNVERIFIED", state="HOLD", reason="INCOMPARABLE",
                    next="Use two complete exports with the same control, date and usage rule.")
    summary = {}
    for key in ("held", "held_won_minor", "open_minor", "unapplied_minor", "expansion_reviews"):
        a, b = left["metrics"][key], right["metrics"][key]
        summary[key] = dict(before=a, after=b, change=b-a)
    def problems(row):
        return {(f["step"], f["record"], code) for f in row["findings"] for code in f["issues"]}
    changed = []
    cleared = introduced = persisting = 0
    for a, b in zip(left["accounts"], right["accounts"], strict=True):
        rt.require(a["account"] == b["account"], "ACCOUNT_KEY")
        old, new = problems(a), problems(b)
        cleared += len(old - new)
        introduced += len(new - old)
        persisting += len(old & new)
        if a != b:
            changed.append(dict(account=a["account"], before=a["state"], after=b["state"],
                                cleared=sorted(old-new), introduced=sorted(new-old),
                                expansion_before=a["expansion"], expansion_after=b["expansion"]))
    out = dict(head, state=right["state"], as_of=after["as_of"], currency=after["currency"],
               population="CHECKED", metrics=summary, accounts_changed=len(changed),
               findings=dict(cleared=cleared, introduced=introduced, persisting=persisting))
    if not aggregate:
        out["changes"] = changed
    return out


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    inputs = cli.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--demo", action="store_true", help="Use the synthetic book and control")
    inputs.add_argument("--book", type=Path, help="A local revenue-book/1 JSON file")
    cli.add_argument("--simulate", nargs="+", choices=REPAIRS, help="Select fictional changes with --demo")
    cli.add_argument("--control", type=Path, help="Independent revenue-control/1 JSON file")
    cli.add_argument("--compare", type=Path, help="A corrected book for the same control")
    cli.add_argument("--aggregate", action="store_true", help="Omit all account and record identifiers")
    cli.add_argument("--view", choices=VIEWS, help="Include the selected SQL view in a detailed review")
    opt = cli.parse_args()
    if opt.demo == bool(opt.control):
        cli.error("Use --demo alone or supply --book and --control together")
    if opt.simulate and (not opt.demo or opt.compare):
        cli.error("Simulate changes only on the bundled demo without a comparison")
    if opt.view and (opt.aggregate or opt.compare):
        cli.error("A view needs a single detailed review")
    try:
        book = simulate(opt.simulate or []) if opt.demo else rt.load(plain(opt.book))
        control = rt.load(plain(HERE / "examples/control.json" if opt.demo else opt.control))
        if opt.compare:
            data = compare(book, rt.load(plain(opt.compare)), control, aggregate=opt.aggregate)
        else:
            data = review(book, control, aggregate=opt.aggregate, view=opt.view)
        data["mode"] = "synthetic" if opt.demo and not opt.compare else "local"
        if opt.simulate:
            data["simulated"] = sorted(opt.simulate)
        print(json.dumps(data, sort_keys=True, allow_nan=False, indent=2))
    except (ValueError, KeyError, OSError, RecursionError, OverflowError, sqlite3.Error):
        cli.error("Check the book, control and local package against their contracts")


if __name__ == "__main__":
    main()
