"""Produce small audience-specific reports. Never embed the source packet or a hidden full-team view."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal
from html import escape

from impact import scale
from local_paths import local_path
from ops_io import decode, private, read, require, write
from seller import brief, instant, money
from suite import read_run
from workspace import load

ROLES = {"seller": "Seller priorities", "revops": "Operations review", "cro": "Pipeline briefing",
         "finance": "Pipeline reconciliation"}


def register(commands):
    cmd = commands.add_parser("report", help="Write a seller, operations, executive or finance report")
    cmd.add_argument("folder", type=local_path)
    cmd.add_argument("--role", required=True, choices=sorted(ROLES))
    cmd.add_argument("--owner", help="Required for a seller report")
    cmd.add_argument("--prior", type=local_path, help="Earlier workspace with the same scope")
    cmd.add_argument("--through", help="Seller handoff through YYYY-MM-DD inclusive. Requires --prior.")
    cmd.add_argument("--run", type=local_path, help="Results from run-all")
    cmd.add_argument("--decisions", type=local_path, help="Team decisions for operations reporting")
    cmd.add_argument("--out", type=local_path, required=True, help="New .html or .json file")


def priced(row):
    return row and not row["finished"] and money(row) is not None


def cash(currency, value):
    digits = scale(currency)
    return f"{currency} {Decimal(value).scaleb(-digits):,.{digits}f}"


def bridge(previous, current):
    """Account for both sides of every movement. An unmatched exit is never treated as a win."""
    buckets = defaultdict(Counter)
    for key in previous.keys() | current.keys():
        a, b = previous.get(key), current.get(key)
        if priced(a):
            group = buckets[a["currency"]]
            start = int(a["amount_minor"])
            group["opening"] += start
            if not b:
                group["absent"] -= start
            elif b["finished"]:
                group["closed"] -= start
            elif not priced(b) or a["currency"] != b["currency"]:
                group["reclassified_out"] -= start
            else:
                group["change"] += int(b["amount_minor"]) - start
        if priced(b):
            group = buckets[b["currency"]]
            end = int(b["amount_minor"])
            group["ending"] += end
            if not a:
                group["entered"] += end
            elif a["finished"]:
                group["reopened"] += end
            elif not priced(a) or a["currency"] != b["currency"]:
                group["reclassified_in"] += end
    for bucket in buckets.values():
        require(sum(v for k, v in bucket.items() if k != "ending") == bucket["ending"], "Movement mismatch.")
    return buckets


def ownership(deals, before, section, notes):
    """Count every retained open row once. Do not impute a missing owner or amount."""
    rows = [d for d in deals.values() if not d["finished"]]
    unassigned = [d for d in rows if not d.get("owner")]
    notes.append(f"Open records retained · {len(rows)}. Assigned · {len(rows)-len(unassigned)}. "
                 f"Unassigned · {len(unassigned)}. RevOps must assign these before seller routing. "
                 "Triage excludes unassigned rows. Reconcile rejected source rows separately.")
    if before:
        transfers = sum(1 for k, d in deals.items() if not d["finished"] and d.get("owner")
                        and before.get(k, {}).get("owner") and before[k]["owner"] != d["owner"])
        notes.append(f"Open deals transferred between named owners · {transfers}. Confirm acceptance.")
    totals = []
    for unit in sorted({d["currency"] for d in rows if priced(d)}):
        group = [d for d in rows if priced(d) and d["currency"] == unit]
        for label, subset in (("Open", group), ("Assigned", [d for d in group if d.get("owner")]),
                              ("Unassigned", [d for d in group if not d.get("owner")])):
            totals.append([label, len(subset), cash(unit, sum(int(d["amount_minor"]) for d in subset))])
    section("Open exposure by assignment", ["Priced records", "Deals", "Amount"], totals)
    return bool(unassigned)


def handoff(items, current, previous, owner, start, end):
    """Enrich tasks in place or append a current-owner task. Never copy prior seller details."""
    present = {item["record"]: item for item in items if item["table"] == "deals"}
    for key, row in sorted(current.items()):
        if row["finished"] or row.get("owner") != owner:
            continue
        old = previous.get(key, {})
        step = row.get("next_step_date")
        transfer = old.get("owner") and old["owner"] != owner
        due = step and start < step <= end
        if not (transfer or due):
            continue
        item = present.get(key)
        if item is None:
            item = dict(record=key, due=step, reason="", action="Review the agreed next step internally.")
            items.append(item)
        reasons = [item["reason"]]
        if transfer:
            reasons.append("Confirm owner handoff")
        if due:
            reasons.append("Next step " + step)
        item["reason"] = " · ".join(filter(None, reasons))
        if row.get("contact_restriction") == "true" or old.get("contact_restriction") == "true":
            item["action"] = "Review the recorded contact restriction internally. Do not initiate outreach."


def report(args):
    graph = load(args.folder)
    require(not private(args.out).is_relative_to(args.folder) and args.out.suffix in (".html", ".json"),
            "Choose a new report file outside the workspace.")
    require(bool(args.owner) == (args.role == "seller"), "Use --owner only with the seller role.")
    through = getattr(args, "through", None)
    require(through is None or (args.prior and args.role == "seller"),
            "Use --through with a seller and --prior.")
    require(args.role != "seller" or not args.prior or through, "Choose --through for a seller handoff.")
    require(not args.decisions or args.role == "revops", "Decision counts apply to operations reports.")
    require(not args.run or args.role != "seller", "Keep workspace-wide results separate from seller reports.")
    prior = load(args.prior) if args.prior else None
    if prior:
        require(instant(prior["at"]) < instant(graph["at"]), "Choose an earlier cut for comparison.")
    run = read_run(args.run, args.folder) if args.run else None
    blocks, notes = [], []
    state = run["state"] if run else "REVIEW"
    if graph["issues"] or prior and prior["issues"]:
        notes.append("Coverage is incomplete. Reconcile exceptions before using these figures.")
        state = "UNVERIFIED"
    if prior:
        from intake import comparison
        reasons = comparison(args.folder, args.prior)
        if prior.get("policy") != graph.get("policy"):
            reasons.append("The operating policy changed. Separate definition changes from commercial movement.")
        if reasons:
            notes.extend(reasons)
            state = "UNVERIFIED"

    def section(title, headers, items):
        blocks.append(dict(title=title, columns=headers, rows=list(items)))

    if args.role == "seller":
        day = brief(graph, args.owner, 100, True, full=True)
        if through is not None:
            start = instant(graph["at"]).date()
            try:
                end = date.fromisoformat(through)
            except ValueError:
                end = None
            require(end and end.isoformat() == through and end >= start, "Choose a date on or after the cut.")
            if reasons:
                notes.append("Handoff withheld. Only the current worklist follows.")
            else:
                handoff(day["priorities"], graph["records"]["deals"], prior["records"]["deals"],
                        args.owner, start.isoformat(), through)
                notes.append("Includes transfers and upcoming deal steps through " + through + ".")
        for label, items in (("Meetings", day["meetings"]), ("Next actions", day["priorities"])):
            section(label, ["Record", "Due", "Why", "Review"],
                    ([item["record"], item["due"] or "Unscheduled", item["reason"], item["action"]] for item in items))
        notes.append("Only assigned work is shown. Verify the buyer's preferences before contact.")
    elif args.role == "revops":
        inventory = decode(read(args.folder / "report.json"))["tools"]
        counts = Counter(item["issue"] for item in decode(read(args.folder / "issues.json")))
        checks = (run or {}).get("checks", {})
        if "renewal" in checks:
            inventory["renewal"] = dict(missing=[] if graph["records"]["accounts"] else ["accounts"], ambiguous=[])
        section("Review coverage", ["Tool", "Result", "Files to resolve"],
                ([k, checks.get(k, {}).get("state", "NOT RUN"), ", ".join(v["missing"] + v["ambiguous"]) or "None"]
                 for k, v in sorted(inventory.items())))
        if checks:
            section("Review findings", ["Tool", "Finding", "Value"],
                    ([k, field, value] for k, check in sorted(checks.items())
                     for field, value in check.get("metrics", {}).items()))
        section("Data exceptions", ["Issue", "Count"], sorted(counts.items()))
        if args.decisions:
            from decisions import book
            from suite import binding
            history, _ = book(args.decisions)
            require(history["workspace"] == binding(args.folder) and history["owner"] is None,
                    "Choose team decisions from the same workspace.")
            section("Decision history", ["Latest status", "Count"], sorted(history["counts"].items()))
            notes.append(f"{history['missing']} previously tracked items absent from this cut. Counts retain their last status.")
            if history["missing"] or any(x["present"] and x["held"] for x in history["items"].values()):
                state = "HOLD" if state == "REVIEW" else state
    else:
        deals = graph["records"]["deals"]
        before = prior["records"]["deals"] if prior else {}
        amounts = bridge(before, deals)
        if prior and (not before or not deals):
            notes.append("One cut has no deal records. Verify its population before interpreting movement.")
            state = "UNVERIFIED"
        unseen = sum(not d["finished"] and not priced(d) for d in deals.values())
        prior_unseen = sum(not d["finished"] and not priced(d) for d in before.values())
        notes.append(f"Unpriced open records excluded from totals · {unseen} current, {prior_unseen} earlier.")
        absent = sum(not row["finished"] and key not in deals for key, row in before.items())
        if absent:
            notes.append(f"Previously open deals absent from the new export · {absent}. Verify them at source.")
        if unseen or prior_unseen or absent:
            state = "UNVERIFIED"
        if not amounts:
            notes.append("No priced open deals in the supplied cuts.")
            state = "UNVERIFIED"
        if args.role == "finance":
            require(prior, "Finance reconciliation requires --prior.")
            order = ["opening", "entered", "reopened", "change", "closed", "absent",
                     "reclassified_out", "reclassified_in", "ending"]
            for currency, bucket in sorted(amounts.items()):
                section(currency + " movement", ["Category", "Amount"],
                        ([k.replace("_", " ").capitalize(), cash(currency, bucket[k])] for k in order))
            notes.append("Closed rows leave open pipeline. Absences need source reconciliation. Currency changes and lost or restored pricing move through reclassification.")
            closed = defaultdict(Counter)
            for key, row in before.items():
                if priced(row) and key in deals and deals[key]["finished"]:
                    tag = deals[key]["lifecycle"]
                    closed[row["currency"], tag].update(count=1, amount=int(row["amount_minor"]))
            section("Closed since prior cut", ["CRM outcome", "Deals", "Prior open value"],
                    ([tag, values["count"], cash(currency, values["amount"])]
                     for (currency, tag), values in sorted(closed.items())))
            notes.append("CRM outcomes are not billing evidence. Verify executed contracts and booking dates.")
        else:
            day = instant(graph["at"]).date()
            for currency, bucket in sorted(amounts.items()):
                rows = [d for d in deals.values() if priced(d) and d["currency"] == currency]
                metrics = [["Open", len(rows), cash(currency, bucket["ending"])]]
                if prior:
                    metrics.append(["Change since earlier cut", "—", cash(currency, bucket["ending"] - bucket["opening"])])
                for name, group in [("Past close", [r for r in rows if r.get("close_date") and r["close_date"] < day.isoformat()]),
                                    ("Next seven days", [r for r in rows if day.isoformat() <= r.get("close_date", "")
                                                         < (day + timedelta(days=7)).isoformat()]),
                                    ("No close date", [r for r in rows if not r.get("close_date")])]:
                    metrics.append([name, len(group), cash(currency, sum(int(x["amount_minor"]) for x in group))])
                section(currency + " outlook", ["Exposure", "Deals", "Amount"], metrics)
        if run:
            section("Review results", ["State", "Tools"], sorted(Counter(x["state"] for x in run["checks"].values()).items()))
        else:
            notes.append("No specialist review attached.")
        notes.append("Open pipeline is an estimate. Keep currencies separate and verify scope before comparing snapshots.")
    if args.role != "seller":
        if ownership(graph["records"]["deals"], prior["records"]["deals"] if prior else {}, section, notes):
            state = "UNVERIFIED"
    doc = dict(schema="audience-report/1", role=args.role, title=ROLES[args.role], state=state, at=graph["at"],
               prior=prior["at"] if prior else None, owner=args.owner, authority="none", sections=blocks, notes=notes)
    write(args.out, html(doc) if args.out.suffix == ".html" else doc)
    return dict(role=args.role, state=state, authority="none", sections=len(blocks))


def html(doc):
    title = escape(doc["title"])
    pieces = ['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">',
              '<meta http-equiv="Content-Security-Policy" content="default-src \'none\';style-src \'unsafe-inline\'">',
              f'<title>{title}</title><style>body{{font:16px/1.5 system-ui;color:#101c32;max-width:980px;margin:4% auto;padding:0 4%}}',
              'h1{font:2.8em Georgia;margin:.4em 0}h2{font-size:1.15em;margin:2em 0 .5em}b{color:#163fff}',
              'div{overflow:auto}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:10px 12px;border-bottom:1px solid #ccd4dd;vertical-align:top;overflow-wrap:anywhere}',
              'th{background:#eff3ff}td:last-child{font-variant-numeric:tabular-nums}small{color:#526073}</style>',
              '<b>ai-gtm.co · Private review</b>', f'<h1>{title}</h1>']
    pieces.append(escape(" · ".join(v for v in (doc["owner"], doc["prior"], doc["at"], doc["state"]) if v)))
    for block in doc["sections"]:
        pieces.append("<h2>" + escape(block["title"]) + "</h2>")
        if not block["rows"]:
            pieces.append("<p>No matching records.</p>")
            continue
        pieces.append("<div><table><tr>" + "".join("<th>" + escape(c) + "</th>" for c in block["columns"]) + "</tr>")
        for row in block["rows"]:
            pieces.append("<tr>" + "".join("<td>" + escape(str(v)) + "</td>" for v in row) + "</tr>")
        pieces.append("</table></div>")
    pieces.extend("<p>" + escape(v) + "</p>" for v in doc["notes"])
    return ("".join(pieces) + "<small>No external action authorized.</small></html>").encode()
