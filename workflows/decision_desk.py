"""Build one self-contained review desk from checked workspace files."""
from base64 import b64encode
from hashlib import sha256
from html import escape
import json
from argparse import Namespace
from pathlib import Path
from tempfile import TemporaryDirectory
import re

import impact
from local_paths import local_path
from ops_io import ROOT, decode, private, read, require, write
import proposals
from seller import instant, money
from workspace import load, workspace


def register(commands):
    dashboard = commands.add_parser("dashboard", help="Write a private interactive revenue desk")
    dashboard.add_argument("--handoff", type=local_path, help="Build a read-only close desk from a desk-cuts/1 index.")
    dashboard.add_argument("--run", type=local_path, help="Results folder from run-all on this workspace")
    dashboard.add_argument("--demo", action="store_true", help="Build the fictional desk without a workspace.")
    dashboard.add_argument("--prior", type=local_path, action="append", default=[],
                           help="Earlier workspace in the same scope. Repeat for a trend.")
    actions = commands.add_parser("proposals", help="Prepare draft tasks, changes, restrictions and approval requests")
    actions.add_argument("--selection", type=local_path, help="Revalidate a selection exported from the desk.")
    value = commands.add_parser("impact", help="Compare expected contribution now and after waiting")
    for cmd in (dashboard, actions, value):
        cmd.add_argument("folder", type=local_path, nargs="?" if cmd == dashboard else None,
                         help="Workspace built with gtm.py workspace")
        cmd.add_argument("--owner", help="Limit output to this seller. Default includes the whole workspace.")
        cmd.add_argument("--out", type=local_path, required=cmd != value,
                         help="New private folder for proposals or new file for a desk or impact report.")
    for cmd in (dashboard, actions):
        cmd.add_argument("--decisions", type=local_path, help="Decision history for this workspace")
        cmd.add_argument("--changes", type=local_path, help="Explicit CRM edits for review.")
    for cmd in (dashboard, value):
        cmd.add_argument("--assumptions", type=local_path, required=cmd == value, help="Deal scenarios CSV")
        cmd.add_argument("--slots", type=int, default=1, help="Independent review slots per currency")


def snapshot(graph, owner):
    rows = []
    for key, deal in graph["records"]["deals"].items():
        if owner and deal.get("owner") != owner:
            continue
        price = money(deal)
        rows.append(dict(id=key, owner=deal.get("owner"), account=deal.get("account_id"),
                         currency=deal.get("currency"), amount=deal.get("amount_minor") if price else None,
                         value=price, stage=deal.get("stage"), close=deal.get("close_date"),
                         source=deal["source"], closed=deal["finished"]))
    return dict(at=graph["at"], issues=graph["issues"], policy=graph.get("policy"), deals=rows)


def history(graph, args):
    require(len(args.prior) <= 24, "Use up to 24 earlier cuts in a single scope.")
    cuts = sorted((snapshot(load(folder), args.owner) for folder in args.prior), key=lambda x: instant(x["at"]))
    cuts.append(snapshot(graph, args.owner))
    require(all(instant(a["at"]) < instant(b["at"]) for a, b in zip(cuts, cuts[1:])),
            "Every prior cut must be distinct and earlier than the current cut.")
    return cuts


def render(payload):
    template = read(ROOT / "workflows/desk.html").decode()
    styles = read(ROOT / "docs/design/fonts.css").decode()
    names = iter(("Display", "Text", "Mono"))
    styles = re.sub(r"font-family:[^;]+;", lambda _: f'font-family:"{next(names)}";', styles)
    credits = "\n\n".join(read(p).decode() for p in sorted((ROOT / "docs/design").glob("*-OFL.txt")))
    script = template.split("<script>")[1].split("</script>")[0]
    key = b64encode(sha256(script.replace("\r\n", "\n").encode()).digest()).decode()
    safe = json.dumps(payload, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    safe = safe.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    page = template.replace("__SCRIPT_HASH__", key).replace("__FONTS__", styles)
    return page.replace("__FONT_TERMS__", escape(credits)).replace("__PAYLOAD__", safe).encode()


def run(args):
    if getattr(args, "handoff", None):
        require(not (args.demo or args.folder or args.prior or args.assumptions or args.changes or args.run
                     or args.decisions or args.slots != 1), "Use --handoff with only --out and optional --owner.")
        from close_desk import generate
        report = generate(args.handoff, args.owner, args.out)
        return dict(state=report["state"], authority="none", external_actions=0,
                    holds=report["holds"], next="Open the private close desk locally.")
    if getattr(args, "demo", False):
        require(not (args.folder or args.prior or args.assumptions or args.changes or args.run or args.decisions),
                "Run the demo without external inputs.")
        fixtures = ROOT / "examples/desk"
        with TemporaryDirectory(dir=private(args.out).parent) as tmp:
            demo = Namespace(**vars(args))
            demo.folder = Path(tmp) / "today"
            demo.prior = [Path(tmp) / "opening", Path(tmp) / "earlier"]
            demo.changes = fixtures / "edits.csv"
            demo.assumptions = fixtures / "assumptions.csv"
            for dest, source, day in [(demo.prior[0], fixtures / "opening", "2026-11-17"),
                                      (demo.prior[1], fixtures / "earlier", "2026-11-24"),
                                      (demo.folder, ROOT / "examples/workspace", "2026-12-01")]:
                workspace(Namespace(folder=source, out=dest, at=day + "T08:00:00-06:00", plan=None, prepare=None))
            return review(demo)
    require(args.folder, "Select a workspace or use dashboard --demo.")
    return review(args)


def prepare(graph, folder, owner, changes):
    """Use identical evidence and proposal revisions for the desk, register and close comparison."""
    report = decode(read(folder / "report.json"))
    for table in graph["records"].values():
        for row in table.values():
            for link in row.get("workflow_links", []):
                link["source_sha256"] = report["files"][link["source"]["file"]]["sha256"]
    work = proposals.agenda(graph, owner)
    return report, work, proposals.propose(graph, work, owner, changes)


def review(args):
    graph = load(args.folder)
    if args.out:
        require(not private(args.out).is_relative_to(args.folder), "Save outputs outside the workspace.")
    if args.owner is not None:
        require(args.owner and any(r.get("owner") == args.owner for t in graph["records"].values()
                                   for r in t.values()), "Unknown owner for this workspace.")
    if args.command == "impact":
        result = impact.evaluate(graph, args.assumptions, args.owner, args.slots)
        if args.out:
            write(args.out, result)
            return dict(state=result["state"], authority="none", deals=len(result["deals"]))
        return result
    report, work, drafts = prepare(graph, args.folder, args.owner, args.changes)
    import decisions
    if args.command == "decisions":
        return decisions.save(args, graph, drafts)
    args.book_scope = None
    if args.decisions:
        history_book = decisions.attach(args.decisions, args.folder, args.owner, drafts)
        args.book_scope = history_book["scope"]
    if args.command == "proposals":
        return proposals.export(graph, drafts, args)
    cuts = history(graph, args)
    currencies = {r["currency"] for cut in cuts for r in cut["deals"] if r["currency"]}
    tools = {k: dict(found=len(v["sources"]) + len(v["projected"]), missing=v["missing"],
                     ambiguous=v["ambiguous"]) for k, v in report["tools"].items()}
    scenarios = impact.evaluate(graph, args.assumptions, args.owner, args.slots) if args.assumptions else None
    state = "HOLD" if (any(c["issues"] for c in cuts) or any(p["status"] == "HOLD" for p in drafts)
                       or scenarios and scenarios["state"] == "HOLD") else "REVIEW"
    if any(c["policy"] != cuts[-1]["policy"] for c in cuts[:-1]):
        state = "UNVERIFIED"
    if args.run:
        require(args.owner is None, "Specialist results cover the team. Omit --run for one seller.")
        from suite import read_run
        execution = read_run(args.run, args.folder)
        if execution["state"] in ("INVALID", "UNVERIFIED") or state == "REVIEW":
            state = execution["state"]
        for name, check in execution["checks"].items():
            # Include the action and owner. Detailed receipts stay in the private run folder.
            if name == "renewal":
                tools[name] = dict(found=int(bool(graph["records"]["accounts"])), missing=[] if graph["records"]["accounts"]
                                   else ["accounts"], ambiguous=[])
            tools[name]["finding"] = {k: check.get(k) for k in ("owner", "state", "reason", "next", "metrics")}
        tools = {k: tools[k] for k in execution["checks"]}
    if args.owner is not None:
        tools = {}
    payload = dict(state=state, demo=args.demo, owner=args.owner, book=args.book_scope,
                   work=work, drafts=drafts, cuts=cuts, tools=tools,
                   scales={k: impact.scale(k) for k in currencies}, impact=scenarios)
    write(args.out, render(payload))
    return dict(state=state, authority="none", open_items=len(work), proposals=len(drafts),
                cuts=len(cuts), next="Open the private HTML file locally. Recheck any selection before use.")
