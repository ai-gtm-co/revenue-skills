"""Discover local reviews and project full private reports into bounded views."""
from collections import Counter
from datetime import date
from itertools import islice
import re

from call_review import FORMATS, QUESTIONS, REQUIREMENTS
from ops_io import Stop, decode, private, read, require
from ops_map import NATIVE
from standup import SCHEMA, STEPS
from week_review import events

OUT = "New private .json file outside repositories. Required for interpretation."
OWNER = "Exact label with --out for a separate owner view. Excluded from interpretation."
PLAN = "Reviewed pipeline-review map in JSON."
CUT = "Reporting date YYYY-MM-DD."
TASKS = {
    "pipeline": dict(
        schema="pipeline-call/1", guide="docs/pipeline-call.md",
        decision="Prepare a pipeline call. Check overdue opportunities, stale next steps and repair needs.",
        required={"file": "One opportunity export with recognizable columns.", "--as-of": CUT},
        optional={"--plan": PLAN, "--owner": OWNER, "--out": OUT},
        evidence="Stable deal ID, owner, stage or outcome, close date, amount, currency, steps and restrictions.",
        errors="Check the reporting date, distinct mapped columns and plan layout. Unknown stages require review.",
        limits="Each check has separate coverage. No forecast, total population claim or contact permission.",
        next="Resolve identities and stages. Check dates even when price is missing. Confirm restrictions internally.",
        example="pipeline examples/call-review/opportunities.csv --as-of 2027-01-15"),
    "inbound": dict(
        schema=SCHEMA, guide="docs/standup.md",
        decision="Prepare an inbound lead standup. Identify disputed owners, collisions and contact restrictions.",
        required={"file": "Original lead export with ID and email columns.", "--as-of": CUT},
        optional={"--owner": OWNER, "--out": OUT},
        evidence="Keep arrival with UTC offset, region, listed owner and every contact flag. Request is optional.",
        errors="Resolve competing or absent ID and email columns. Missing contact evidence holds rows.",
        limits="No assignment, acceptance, merge, routing or permission to contact.",
        next="Reconcile identities and restrictions in the original. Verify accepted ownership separately.",
        example="inbound examples/standup/leads.csv --as-of 2026-04-09"),
    "week": dict(
        schema="pipeline-week/1", guide="docs/week.md",
        decision="Explain weekly pipeline movement, missing deals, slips and stage rule changes.",
        required={"before": "Opening export.", "after": "Later export of the same scope.",
                  "--from-date": "Earlier date YYYY-MM-DD.", "--as-of": CUT},
        optional={"--before-plan": PLAN, "--plan": PLAN, "--rules": "JSON opening and current stage lists.",
                  "--out": OUT},
        evidence="Unique stable IDs and resolved outcomes at both cuts. Check owner, close date, amount and currency.",
        errors="Use increasing dates. Resolve blank, padded or duplicate IDs and unresolved stages before comparing.",
        limits="Disappearance cannot establish a loss. A CRM win cannot prove a booking. Missing prices withhold money.",
        next="Reconcile missing IDs and open evidence across both cuts. Verify wins against billing.",
        example="week examples/week/before.csv examples/week/after.csv --from-date 2027-01-12 "
                "--as-of 2027-01-19 --rules examples/week/stages.json"),
}


def register(cmd, local_path):
    p = cmd("task", "List or search local tasks, or interpret a full private workflow JSON file.")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--search", help="Match all words in a task name, decision or evidence.")
    mode.add_argument("--read", type=local_path, help="Full pipeline, inbound or week --out JSON without --owner.")
    p.add_argument("--view", choices=("executive", "operator", "exceptions"), help="Default executive.")
    p.add_argument("--private", action="store_true", help="Required for exception IDs and source row numbers.")
    p.add_argument("--limit", type=int, help="Exceptions per page, 1 to 50 (default 10).")
    p.add_argument("--offset", type=int, help="Zero-based exception offset (default 0).")


def catalog(query):
    tasks = []
    for name, spec in TASKS.items():
        text = " ".join((name, spec["decision"], spec["evidence"])).casefold()
        if all(word in text for word in query.casefold().split()):
            example = f"python -I -B -S ops.py {spec['example']} --out ../{name}.json"
            tasks.append(dict(spec, task=name, example=example))
    return dict(schema="operator-tasks/1", state="REVIEW", authority="none", tasks=tasks,
                formats=["CSV or delimited text", "JSON records", "JSON Lines", "stored XLSX values"],
                file_limits="docs/operations.md#file-boundaries",
                interpret="python -I -B -S ops.py task --read ../REPORT.json --view operator",
                views={"executive": "Default counts", "operator": "Counts, coverage and reasons",
                       "exceptions": "Requires --private. Use --limit 1 to 50 and --offset from page.next_offset."},
                skills=dict(catalog="catalog.json", search="python -I -B -S gtm.py find WORDS",
                            describe="python -I -B -S gtm.py agent SKILL --describe"),
                exits={"0": "REVIEW. Inspect the result. No action authorized.",
                       "2": "INVALID. Check arguments, private paths, formats and full report schema.",
                       "3": "HOLD. Review outstanding checks or changes.",
                       "4": "UNVERIFIED. Reconcile missing evidence before relying on movement."},
                next="Read the task guide and confirm inputs." if tasks else "Try fewer words or search catalog.json.")


INVALID = "Use an unchanged full pipeline, inbound or week --out JSON file. Omit --owner when generating it."
PIPELINE_CODES = set(QUESTIONS) | {
    "missing_deal_id", "check_deal_id", "duplicate_id", "conflicting_id", "missing_owner", "check_owner",
    "unmapped_pipeline", "invalid_outcome_flag", "conflicting_stage", "unmapped_stage",
    "missing_stage", "check_stage", "missing_amount_minor", "check_amount_minor", "missing_currency", "check_currency",
}


def counts(group, keys):
    require(isinstance(group, dict) and group.keys() == set(keys)
            and all(type(n) is int and n >= 0 for n in group.values()), INVALID)
    return group


def labels(values, allowed):
    return isinstance(values, list) and len(set(values)) == len(values) and set(values) <= allowed


def records(report, name):
    rows = report["records"]
    require(isinstance(rows, list) and rows and type(report["rows"]) is int and len(rows) == report["rows"], INVALID)
    pipeline = name == "pipeline"
    allowed = PIPELINE_CODES if pipeline else STEPS.keys()
    seen, checks, issues = set(), Counter(), Counter()
    for row in rows:
        number, codes = row["row"], row["issues"]
        require(type(number) is int and number >= 2 and number not in seen and isinstance(row["id"], str)
                and isinstance(row["owner"], str) and labels(codes, allowed)
                and row["contact_restriction"] in ("unknown", "restricted", "not_flagged")
                and (row["contact_restriction"] == "restricted") == ("contact_restricted" in codes), INVALID)
        seen.add(number)
        issues.update(codes)
        if pipeline:
            require(labels(row["eligible"], REQUIREMENTS.keys()), INVALID)
            checks.update(row["eligible"])
        else:
            require(row["state"] == ("HOLD" if codes else "REVIEW") and isinstance(row["evidence"], dict), INVALID)
    require(counts(report["issues"], issues) == dict(issues), INVALID)
    missing = report["unavailable_fields"]
    require(labels(missing, FORMATS.keys() if pipeline else {"owner", "region", "arrived", "contact"}), INVALID)
    held = sum(bool(row["issues"]) for row in rows)
    summary = dict(rows=len(rows), needs_check=held,
                   restricted=sum(r["contact_restriction"] == "restricted" for r in rows),
                   restriction_unknown=sum(r["contact_restriction"] == "unknown" for r in rows))
    coverage = report["coverage"]
    blocked = bool(issues)
    if pipeline:
        require(isinstance(report["repair_queue"], list) and len(report["repair_queue"]) == report["repair_rows"]
                and labels(report["ambiguous_fields"], set(missing)), INVALID)
        blocked |= bool(report["ambiguous_fields"] or set(missing).intersection(NATIVE["pipeline-review"].split()))
        for key in REQUIREMENTS:
            data = coverage[key]
            require(data["eligible"] == checks[key] and data["excluded"] == len(rows) - checks[key], INVALID)
        unpriced = sum("past_close" in r["issues"] and "financial" not in r["eligible"] for r in rows)
        summary.update(overdue_checked=checks["overdue"], past_close=issues["past_close"], overdue_unpriced=unpriced)
        require(unpriced == report["overdue_unpriced_rows"], INVALID)
        detail = dict(eligible={k: checks[k] for k in REQUIREMENTS}, repair_rows=len(report["repair_queue"]),
                      ambiguous_fields=report["ambiguous_fields"])
    else:
        unowned = sum(not r["owner"] for r in rows)
        require(coverage["population"] == "UNVERIFIED" and coverage["new_assignments"] == 0
                and coverage["without_owner"] == unowned and coverage["needs_check"] == held
                and coverage["clear_for_review"] == len(rows) - held and coverage["rows"] == len(rows)
                and coverage["listed_with_checks"] == held - unowned, INVALID)
        summary.update(without_owner=unowned, clear_for_review=len(rows) - held)
        detail = dict(listed_with_checks=held - unowned)
    require(report["state"] == ("HOLD" if blocked else "REVIEW"), INVALID)
    detail.update(issues=dict(issues), unavailable_fields=missing)
    items = (dict(row=r["row"], id=r["id"], issues=r["issues"], contact_restriction=r["contact_restriction"])
             for r in rows if r["issues"])
    return summary, detail, held, items


def weekly(report):
    changes, coverage = report["changes"], report["coverage"]
    require(isinstance(changes, list) and date.fromisoformat(report["from_date"]).isoformat()
            == report["from_date"] < report["as_of"] and re.fullmatch("[0-9a-f]{64}", report["before_sha256"]), INVALID)
    missing = counts(coverage["missing"], ("price", "owner", "close_date"))
    keys = ("before", "after", "matched", "open_observations")
    size = counts({k: coverage[k] for k in keys}, keys)
    require(0 < min(size["before"], size["after"]) and size["matched"] <= min(size["before"], size["after"])
            and max(missing.values()) <= size["open_observations"] <= size["before"] + size["after"], INVALID)
    seen, totals = set(), Counter()
    for change in changes:
        ref, a, b = change["id"], change["before"], change["after"]
        require(isinstance(ref, str) and ref and ref not in seen and (a or b), INVALID)
        seen.add(ref)
        for side in (a, b):
            if side is not None:
                require(type(side["row"]) is int and side["row"] >= 2 and side["outcome"] in
                        ("open", "won", "lost", "closed") and side["finished"] is (side["outcome"] != "open"), INVALID)
        require(change["events"] and change["events"] == events(a, b), INVALID)
        totals.update(change["events"])
    require(counts(report["counts"], totals) == dict(totals), INVALID)
    absent = totals["absent"] + totals["absent_closed"]
    require(absent == size["before"] - size["matched"] and totals["entered"] + totals["first_seen_closed"]
            == size["after"] - size["matched"] and len(changes) <= size["after"] + absent, INVALID)
    gaps = absent or any(missing.values())
    require(report["state"] == ("UNVERIFIED" if gaps else "HOLD" if changes else "REVIEW")
            and ("bridge_minor" in report) == (not missing["price"]), INVALID)
    summary = dict(size, from_date=report["from_date"], changed_ids=len(changes), disappeared=absent,
                   missing=missing, money_withheld=bool(missing["price"]))
    items = (dict(id=c["id"], events=c["events"], before_row=(c["before"] or {}).get("row"),
                  after_row=(c["after"] or {}).get("row")) for c in changes)
    return summary, dict(events=dict(totals)), len(changes), items


def task(args):
    paging = args.limit is not None or args.offset is not None
    if args.read is None:
        require(not (args.view or args.private or paging), "Select --read before requesting a view.")
        return catalog(args.search or "")
    view = args.view or "executive"
    require((view == "exceptions") == args.private and (args.private or not paging),
            "Use --view exceptions with --private for pages. Omit private and paging flags for aggregate views.")
    limit = 10 if args.limit is None else args.limit
    offset = 0 if args.offset is None else args.offset
    require(1 <= limit <= 50 and offset >= 0, "Use --limit 1 to 50 and a nonnegative --offset.")
    raw = read(private(args.read))
    try:
        report = decode(raw)
        name = next(k for k, spec in TASKS.items() if spec["schema"] == report["schema"])
        require(report["authority"] == "none" and report["population"] == "UNVERIFIED"
                and date.fromisoformat(report["as_of"]).isoformat() == report["as_of"]
                and re.fullmatch("[0-9a-f]{64}", report["input_sha256"]), INVALID)
        summary, detail, total, items = weekly(report) if name == "week" else records(report, name)
    except (ValueError, TypeError, KeyError, AttributeError, StopIteration, OverflowError, RecursionError):
        raise Stop(INVALID) from None
    spec = TASKS[name]
    result = dict(schema="operator-view/1", task=name, source_schema=spec["schema"], view=view,
                  state=report["state"], population="UNVERIFIED", authority="none", as_of=report["as_of"],
                  summary=summary, limits=spec["limits"], next=spec["next"], guide=spec["guide"])
    if summary.get("money_withheld"):
        result["next"] = "Recover missing open prices and currencies at both cuts. Reconcile scope before using changes."
    elif "contact" in detail.get("unavailable_fields", []):
        result["next"] = "Recover all contact flags from the original export. Keep outreach blocked."
    if view != "executive":
        result["detail"] = detail
    if args.private:
        require(offset < total or offset == 0, "Use a returned next_offset on the same unchanged report.")
        page = list(islice(items, offset, offset + limit))
        for item in page:
            if len(item["id"]) > 256 or not item["id"].isprintable():
                item.update(id=None, id_withheld=True)
        result["page"] = dict(total=total, offset=offset, limit=limit, items=page,
                              next_offset=offset + limit if offset + limit < total else None)
    return result
