"""Recreate the offline guide using only bundled, reviewed fictional inputs."""
import argparse
from itertools import combinations
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "workflows"))
import book
import campaign_cash
import play
from library import CATALOG, rt

SOURCE = ROOT / "tools/workbench"
GUIDE = ROOT / "docs/workbench.html"


def campaign_cases(keys, expected):
    files = campaign_cash.demo(keys)
    result = []
    for basis in campaign_cash.CLOCKS:
        choices = [campaign_cash.review(*files, basis=basis, model=m) for m in campaign_cash.MODELS]
        base = choices[1]
        if any(c["population"] != "CHECKED" or c["totals"] != base["totals"] or
               any(c["totals"][k] != expected[k] for k in campaign_cash.AMOUNTS) for c in choices):
            raise ValueError("The campaign and billing views disagree")
        wins = []
        for row in files[0]["tables"]["deals"]:
            r = campaign_cash.review(*files, basis=basis, deal=row["id"])["trace"]
            wins.append({k: v for k, v in r.items() if k != "selected"})
        result.append(dict(totals=base["totals"], missing=base["unattributed"],
                           shifted=base["first_to_last_shift"]["applied_minor"], state=base["state"],
                           campaigns=[c["campaigns"] for c in choices], wins=wins))
    return result


def operations_cases():
    """Compile real calculation results. The offline page never receives an outside extract."""
    import operations as op
    variants = []
    for mask in range(32):
        sample = op.example(bool(mask & 1))
        change = dict(schema="planning-overlay/1", slip=["P4"] if mask & 8 else [],
                      stress_bps=2000 if mask & 16 else 1000, seats=[dict(id="R5", slots=0)] if mask & 4 else [],
                      enable_rules=["Z4"] if mask & 2 else [], disable_rules=[] if mask & 2 else ["Z4"])
        batch = op.overlay(sample, change)
        report = op.review(batch)
        checks = report["checks"]
        amounts = {r["id"]: r["amount_minor"] for r in batch["tables"]["deals"]}
        accounts = []
        for i in range(1, 9):
            key = "C" + str(i)
            rows = op.trace(batch, report, key)["checks"]
            migration = rows[op.MIGRATE][0]["values"]
            lead = rows[op.ROUTE][0]["values"]
            money = rows[op.FORECAST]
            flags = {name: sorted({e for row in group for e in row["issues"]})
                     for name, group in rows.items() if any(row["issues"] for row in group)}
            accounts.append(dict(
                key=key, action=migration["action"], fields=(migration["plan"] or {}).get("changed_fields", []),
                delivery=[r["values"]["state"] for r in rows[op.DELIVER]],
                old=lead["baseline"], new=lead["proposal"], flags=flags,
                bookings=[dict(id=x["id"], matches=len(x["values"]["versions"])) for x in rows[op.GRAIN]],
                deals=[dict(id=x["id"], value=amounts[x["id"]], status=x["values"]["status"],
                            weight=x["values"]["base_minor"]) for x in money]))
        metrics = {k: checks[k]["metrics"] for k in op.NAMES}
        variants.append(dict(state=report["state"], gates=report["gates"], accounts=accounts,
                             rate=metrics[op.FORECAST], route=metrics[op.ROUTE], crm=metrics[op.MIGRATE],
                             grain=metrics[op.GRAIN], sync=metrics[op.DELIVER], receipt=metrics[op.PARITY],
                             change=change))
    return variants


def linked_cases():
    """Compile every combination with the exact local skills, including partial repairs."""
    import desk
    results = {}
    for key, names in desk.DESKS.items():
        cuts = [desk.demo(key), desk.demo(key, names)]
        variants = []
        for mask in range(16):
            inputs = {k: cuts[(mask >> i) & 1][k] for i, k in enumerate(names)}
            result = desk.review(key, inputs)
            if result["population"] != "CHECKED" or result["state"] != ("REVIEW" if mask == 15 else "HOLD"):
                raise ValueError("Review linked evidence for " + key)
            variants.append(dict(state=result["state"], metrics=result["metrics"], trace=result["trace"],
                                 steps=[result["checks"][k]["state"] for k in names], next=result["queue"][0]))
        results[key] = variants
    return results


def data():
    import tradeoffs
    import desk
    stress = {name: tradeoffs.analyze(name, desk.demo(name, desk.DESKS[name]))["scenarios"]
              for name in tradeoffs.DESKS}
    terms = rt.load(ROOT / "workflows/terms.json")
    if terms.keys() != CATALOG.keys():
        raise ValueError("Search vocabulary has drifted")
    cases = {}
    control = rt.load(ROOT / "workflows/examples/control.json")
    for count in range(len(book.REPAIRS)+1):
        for keys in combinations(book.REPAIRS, count):
            result = book.review(book.simulate(keys), control)
            if result["population"] != "CHECKED" or result["currency"] != "USD":
                raise ValueError("Review the simulation assumptions")
            mask = sum(1 << i for i, key in enumerate(book.REPAIRS) if key in keys)
            cases[str(mask)] = dict(metrics=result["metrics"], count=sum(result["issues"].values()),
                                    accounts=result["accounts"],
                                    attribution=campaign_cases(keys, result["metrics"]),
                                    billing=result["checks"]["invoice-reconciliation"]["metrics"])
    if (cases["0"]["count"], cases["15"]["count"]) != (8, 0):
        raise ValueError("Check the exception and corrected scenarios")
    recipes = []
    for row in play.recipes().values():
        initial, other = play.review(row), play.review(row, practice=True)
        recipes.append({**row, "first": initial["steps"], "other": other["steps"]})
    skills = []
    for key, entry in CATALOG.items():
        base = ROOT / "skills" / key
        typed = (base / "references/input.schema.json").is_file()
        summary = play.summary(key, [])
        skills.append({**entry, "terms": terms[key], "typed": typed, "sample": summary,
                       "decision": rt.load(base / "references/decision.json")})
    return dict(skills=skills, cases=cases, recipes=recipes, changes=list(book.REPAIRS),
                operations=operations_cases(), desks=linked_cases(), stress=stress)


def compile_page():
    raw = json.dumps(data(), separators=(",", ":"), allow_nan=False, ensure_ascii=True)
    safe = raw.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    text = (SOURCE / "page.html").read_text("utf8")
    for marker, value in (("STYLE", (SOURCE / "guide.css").read_text("utf8")),
                          ("SCRIPT", (SOURCE / "guide.js").read_text("utf8")), ("DATA", safe)):
        token = "@@" + marker + "@@"
        if text.count(token) != 1:
            raise ValueError("Template marker")
        text = text.replace(token, value)
    return text


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    dest = cli.add_mutually_exclusive_group(required=True)
    dest.add_argument("--check", action="store_true", help="Match the included page without writing")
    dest.add_argument("--out", type=Path, help="Write a new HTML file")
    opts = cli.parse_args()
    result = compile_page()
    if opts.check:
        if result != GUIDE.read_text("utf8"):
            cli.error("The workbench differs from the checked examples")
        print("Verified 16 scenarios, 96 campaign comparisons, 256 linked reviews, 80 planning scenarios, 29 plays and 116 skill summaries.")
    else:
        if opts.out.suffix.lower() != ".html":
            cli.error("Use a new .html path")
        try:
            with opts.out.open("x", encoding="utf8", newline="\n") as target:
                target.write(result)
        except OSError:
            cli.error("Choose an unused filename in an existing folder")


if __name__ == "__main__":
    main()
