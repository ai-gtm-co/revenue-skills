"""Inspect exports, prepare a worklist and measure decisions against recorded outcomes."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "workflows")]
from local_paths import local_path
from ops_io import Stop, private
from ops_map import contracts, convert, inspect, triage


def parser():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = p.add_subparsers(required=True, dest="command")

    def cmd(name, help_text):
        return commands.add_parser(name, help=help_text, description=help_text, allow_abbrev=False)

    targets = cmd("targets", "List companion CSVs and skill table contracts.")
    targets.add_argument("filter", nargs="?", default="")
    scan = cmd("inspect", "Rank matching tables or draft a private mapping. No raw cell values are printed.")
    scan.add_argument("file", type=local_path)
    choice = scan.add_mutually_exclusive_group()
    choice.add_argument("--target", help="Use targets to find a table name, such as weekly-close.")
    choice.add_argument("--fields", help="Custom comma-separated output names.")
    scan.add_argument("--headers", action="store_true", help="Include private header names.")
    scan.add_argument("--plan", type=local_path, help="New private map file. Use with --target or --fields.")
    scan.add_argument("--header-row", type=int, default=1)
    scan.add_argument("--sheet", type=int, default=1)
    scan.add_argument("--encoding", choices=["auto", "utf-8-sig", "utf-16", "cp1252", "latin-1"], default="auto")
    scan.add_argument("--delimiter", choices=["auto", ",", ";", "|", "tab"], default="auto")
    quick = cmd("triage", "Check a deal export and isolate unresolved stages before ranking open deals.")
    quick.add_argument("file", type=local_path)
    quick.add_argument("--as-of", required=True, help="Cut date, YYYY-MM-DD.")
    quick.add_argument("--plan", type=local_path, help="Optional reviewed pipeline-review mapping.")
    quick.add_argument("--control", type=local_path, help="Separate report-counts/1 file.")
    quick.add_argument("--scope", help="Exact scope key for the separate report.")
    quick.add_argument("--strict", action="store_true",
                       help="Require matching totals, independent deal_ids and no excluded rows.")
    quick.add_argument("--out", type=local_path, help="New private CSV of record-level exceptions.")
    apply = cmd("convert", "Apply a reviewed mapping to an export. Unselected columns stay behind.")
    apply.add_argument("file", type=local_path)
    apply.add_argument("--plan", required=True, type=local_path)
    apply.add_argument("--approve", action="store_true", help="Confirm the mapping, units and discarded columns.")
    apply.add_argument("--out", required=True, type=local_path)
    review = cmd("review", "Run a typed review and append a dated queue to a private book.")
    review.add_argument("skill")
    mode = review.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", choices=["input", "repaired"])
    mode.add_argument("--tables", type=local_path)
    mode.add_argument("--input", type=local_path, help="Prepared skill input JSON.")
    review.add_argument("--register", type=local_path)
    review.add_argument("--assign", type=local_path, help="Optional id,owner,due CSV.")
    review.add_argument("--due-days", type=int, default=1, help="Calendar days for new items, default 1.")
    review.add_argument("--book", required=True, type=local_path)
    cmd("history", "Verify a book and show changes by cut.").add_argument("book", type=local_path)
    evidence = cmd("evidence", "Bind a connected review to its route inputs or replay a saved manifest.")
    evidence.add_argument("route", choices=["inbound", "correction", "outbound", "pipeline", "quality", "terms"])
    action = evidence.add_mutually_exclusive_group(required=True)
    action.add_argument("--out", type=local_path)
    action.add_argument("--verify", type=local_path)
    carry = cmd("carry", "Replay an inbound review and prepare its correction packet.")
    for task in (evidence, carry):
        task.add_argument("folder", type=local_path)
        task.add_argument("--tools-dir", type=local_path, default=ROOT.parent, help="Parent of trusted companion checkouts.")
    carry.add_argument("--manifest", type=local_path, required=True)
    carry.add_argument("--at", required=True, help="Review time in UTC.")
    carry.add_argument("--slots", type=int, required=True)
    carry.add_argument("--out", type=local_path, required=True)
    source = cmd("source", "Read selected columns from an approved source. Network access requires --live.")
    source.add_argument("source", choices=["sqlite", "warehouse", "objects", "query", "odata", "messages"])
    source.add_argument("--database", type=local_path)
    source.add_argument("--client", type=local_path, help="Trusted local psql executable.")
    source.add_argument("--host", help="Approved HTTPS hostname, without a path or protocol.")
    source.add_argument("--version", help="Version for query mode.")
    source.add_argument("--table", help="Table or collection name.")
    source.add_argument("--fields", required=True)
    source.add_argument("--limit", type=int, default=10000)
    source.add_argument("--live", action="store_true")
    source.add_argument("--out", type=local_path, required=True)
    score = cmd("evaluate", "Compare two historical rankings at identical capacity.")
    score.add_argument("ranking", type=local_path)
    score.add_argument("outcomes", type=local_path)
    score.add_argument("--as-of", required=True, help="ISO timestamp with offset.")
    score.add_argument("--days", type=int, required=True, help="Outcome horizon.")
    score.add_argument("--capacity", type=int, required=True, help="Available slots per window.")
    score.add_argument("--out", type=local_path, help="New private file including record IDs and changed picks.")
    import field_review
    field_review.register(cmd, local_path)
    import call_review
    import standup
    import week_review
    import operator_tasks
    import recurring
    for workflow in (call_review, standup, week_review, operator_tasks, recurring):
        workflow.register(cmd, local_path)
    return p


def run(args):
    if getattr(args, "out", None):
        private(args.out)
    if args.command == "task":
        from operator_tasks import task
        return task(args)
    if args.command == "recurring":
        from recurring import recurring
        return recurring(args)
    if args.command == "pipeline":
        from call_review import pipeline
        return pipeline(args)
    if args.command == "inbound":
        from standup import inbound
        return inbound(args)
    if args.command == "week":
        from week_review import week
        return week(args)
    if args.command == "pilot":
        from field_review import pilot
        return pilot(args)
    if args.command == "targets":
        return {"targets": [{"name": n, "fields": f, "also_need": a} for n, f, a in contracts() if args.filter in n]}
    if args.command == "inspect":
        return inspect(args)
    if args.command == "triage":
        return triage(args)
    if args.command == "convert":
        return convert(args)
    if args.command == "source":
        from ops_sources import pull
        return pull(args)
    if args.command == "evaluate":
        from ops_outcomes import evaluate
        return evaluate(args)
    import ops_review
    return {"review": ops_review.review, "history": ops_review.history,
            "evidence": ops_review.evidence, "carry": ops_review.carry}[args.command](args)


def main():
    args = parser().parse_args()
    try:
        answer = run(args)
    except Stop as exc:
        answer = dict(state="INVALID", next=str(exc))
    except FileExistsError:
        answer = dict(state="INVALID", next="Choose a new private destination. Existing files are preserved.")
    except Exception as exc:
        # Provider responses, paths and validation exceptions can contain private values.
        data = getattr(exc, "data", {})
        if str(exc) in {"POPULATION_MISMATCH", "INDEPENDENT_CONTROL", "CONTROL_EXPIRED", "CONTROL_SCOPE"}:
            answer = dict(state="UNVERIFIED", next="Reconcile the independent register before recording a cut.")
        else:
            answer = dict(state="INVALID", next=data.get("next", "Check the input format, required controls and local permissions."))
    answer.setdefault("state", "REVIEW")
    answer["authority"] = "none"
    print(json.dumps(answer, ensure_ascii=True, indent=2, allow_nan=False))
    return {"INVALID": 2, "HOLD": 3, "UNVERIFIED": 4, "REVIEW": 0}.get(answer["state"], 2)


if __name__ == "__main__":
    raise SystemExit(main())
