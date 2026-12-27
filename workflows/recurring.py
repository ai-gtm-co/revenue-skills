"""Append exploratory raw-export reviews to a private, local book."""
from argparse import Namespace
from collections import defaultdict
from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from call_review import pipeline
from ops_io import Stop, decode, digest, normalized, parse, private, read, require, write
from standup import inbound

ENGINES = {"pipeline": pipeline, "inbound": inbound}
CONFIG = {"schema", "workflow", "scope", "version", "valid_from", "valid_through", "headers", "layout"}
HISTORY_ERROR = "History changed. Recover the original private book before continuing."
IDENTITY_ERRORS = {"missing_id", "check_id", "missing_deal_id", "check_deal_id", "duplicate_id"}


def register(cmd, local_path):
    p = cmd("recurring", "Track exploratory pipeline or inbound checks across dated raw exports.")
    p.add_argument("file", nargs="?", type=local_path, help="Original export. Omit for --verify.")
    p.add_argument("--book", type=local_path, required=True, help="Dedicated private directory.")
    p.add_argument("--config", type=local_path, help="Dated recurring-config/1 JSON. See docs/recurring.md.")
    p.add_argument("--as-of", help="Reporting cut, YYYY-MM-DD.")
    p.add_argument("--exported-on", help="Source snapshot date, YYYY-MM-DD. Must match the cut.")
    p.add_argument("--plan", type=local_path, help="Optional reviewed pipeline-review map, fixed for this book.")
    p.add_argument("--verify", action="store_true", help="Check the book and summarize its latest cut.")
    p.add_argument("--confirm-reorder", action="store_true",
                   help="Confirm that columns and their values moved together. Exact headers still required.")
    p.add_argument("--owner", help="With --verify and --out, select one exact current owner.")
    p.add_argument("--out", type=local_path, help="New private owner JSON outside the book.")


def calendar(value):
    try:
        if date.fromisoformat(value).isoformat() == value:
            return value
    except (ValueError, TypeError):
        pass
    raise Stop("Use valid calendar dates in YYYY-MM-DD form.")


def settings(data, cut, prior):
    config = decode(data)
    require(isinstance(config, dict) and config.keys() == CONFIG and config["schema"] == "recurring-config/1"
            and config["workflow"] in ENGINES and isinstance(config["scope"], str) and config["scope"].strip()
            and type(config["version"]) is int and config["version"] >= 1,
            "Check the recurring-config/1 keys, workflow, scope and positive integer version.")
    require(calendar(config["valid_from"]) <= cut <= calendar(config["valid_through"]),
            "Use a configuration effective on the reporting date.")
    if prior and prior["config_sha256"] != digest(data):
        require(config["version"] > prior["version"] and config["valid_from"] > prior["as_of"],
                "Use the original configuration or a higher version effective after the prior cut.")
    return config


def fingerprint(data, config, plan, confirm_reorder):
    # Bind both the original bytes and the row multiset, including unused source fields.
    if plan is not None:
        require(config["workflow"] == "pipeline", "Inbound requires the original export without a conversion plan.")
        options = decode(plan)["options"]
    else:
        options = {"deal_report": config["workflow"] == "pipeline"}
    headers, rows, layout = parse(data, **options)
    expected = config["headers"]
    require(isinstance(expected, list) and len(headers) == len(expected) == len(set(expected))
            and set(headers) == set(expected) and layout == config["layout"],
            "Headers or layout changed. Inspect the original export and review the configuration.")
    require(headers == expected or confirm_reorder,
            "Check that values moved with the headers before using --confirm-reorder.")
    # Preserve the original book's column order when detecting a replay.
    index = {name: i for i, name in enumerate(headers)}
    order = [index[name] for name in expected]
    hashes = sorted(digest(json.dumps([row[i] for i in order], separators=(",", ":")).encode()) for row in rows)
    return digest("".join(hashes).encode())


def ledger(book):
    """Check every numbered revision and all its bound files before using even the last one."""
    prior = parent = None
    seen = set()
    for index, folder in enumerate(sorted(book.iterdir()), 1):
        require(folder.name == f"{index:06d}" and folder == folder.resolve(), HISTORY_ERROR)
        payload = read(folder / "review.json")
        item = decode(payload)
        files = {"review.json", "digest.txt", "report.json", "config.json"}
        if item["plan_sha256"] is not None:
            files.add("plan.json")
            require(digest(read(folder / "plan.json")) == item["plan_sha256"], HISTORY_ERROR)
        head = digest(payload)
        require({p.name for p in folder.iterdir()} == files and read(folder / "digest.txt") == (head + "\n").encode()
                and item["schema"] == "recurring-review/1" and item["revision"] == folder.name
                and item["parent"] == parent and digest(read(folder / "report.json")) == item["report_sha256"]
                and digest(read(folder / "config.json")) == item["config_sha256"]
                and item["rows_sha256"] not in seen and item["input_sha256"] not in seen
                and (not prior or prior["as_of"] < item["as_of"]), HISTORY_ERROR)
        seen.update((item["rows_sha256"], item["input_sha256"]))
        prior, parent = item, head
    return prior, parent, seen


def indexed(report):
    """Only exact, unambiguous engine IDs and owners can support a comparison."""
    rows, owners, variants = {}, {}, defaultdict(set)
    for row in report["records"]:
        owner = row["owner"]
        if owner:
            variants[normalized(owner)].add(owner)
        if IDENTITY_ERRORS.isdisjoint(row["issues"]):
            rows[row["id"]] = row
    for ref, row in rows.items():
        label = row["owner"]
        if label and len(variants[normalized(label)]) == 1 and (
                "eligible" not in row or "ownership" in row["eligible"]):
            owners[ref] = label
    return rows, owners


def can_resolve(row, code):
    if code == "contact_restricted":
        return False
    if code in {"check_contact", "check_restriction", "missing_contact"}:
        return row["contact_restriction"] != "unknown"
    if code in {"past_close", "stale_next_step"}:
        return ("overdue" if code == "past_close" else "staleness") in row["eligible"]
    if "lifecycle" in row and code.endswith(("_date", "_next_step", "_currency", "_minor")):
        return row["lifecycle"] == "open"
    return True


def compare(report, before, prior):
    rows, owners = indexed(report)
    earlier, previous = indexed(before) if before else ({}, {})
    absent = set(prior["absent_ids"]) if prior else set()
    absent.update(earlier)
    transfers = [dict(id=ref, previous=previous[ref], current=owners[ref])
                 for ref in sorted(previous.keys() & owners.keys()) if previous[ref] != owners[ref]]
    # Never pick a duplicate winner. Keep a negative observation even from a disputed occurrence.
    blocked = set(prior["blocked_ids"]) if prior else set()
    blocked.update(r["id"].strip() for r in report["records"]
                   if r["id"].strip() and r["contact_restriction"] == "restricted")
    active = {tuple(pair) for pair in prior["active"]} if prior else set()
    closed = {tuple(pair) for pair in prior["closed"]} if prior else set()
    current = {(ref, code) for ref, r in rows.items() for code in r["issues"]}
    deferred = {(ref, code) for ref, code in active - current
                if ref not in rows or not can_resolve(rows[ref], code)}
    resolved = active - current - deferred
    changes = dict(new=sorted(current - active - closed), persistent=sorted(current & active),
                   resolved=sorted(resolved), reopened=sorted(current & closed), deferred=sorted(deferred))
    withheld = sorted(blocked.intersection(rows) - {ref for ref, code in current if code == "contact_restricted"})
    return dict(changes=changes, transfers=transfers, blocked_ids=sorted(blocked), retained_blocks=withheld,
                active=sorted(current | deferred), closed=sorted((closed | resolved) - current),
                unknown_restrictions=sum(r["contact_restriction"] == "unknown" for r in report["records"]),
                unmatched_rows=len(report["records"]) - len(rows),
                absent_ids=sorted(absent - rows.keys()))


def summary(item):
    return dict(schema="recurring-summary/1", workflow=item["workflow"], revision=item["revision"],
                as_of=item["as_of"], state=item["state"], authority="none", population="UNVERIFIED",
                exploratory=True, rows=item["rows"], unmatched_rows=item["unmatched_rows"],
                unknown_restrictions=item["unknown_restrictions"],
                absent_ids=len(item["absent_ids"]), retained_blocks=len(item["retained_blocks"]),
                changes={k: len(v) for k, v in item["changes"].items()}, transfers=len(item["transfers"]),
                active=len(item["active"]), next="Review private evidence internally. No signoff or contact.")


def owner_view(args, item, report):
    require(args.owner and args.out and args.out.suffix.lower() == ".json" and not args.out.is_relative_to(args.book),
            "Use an exact --owner with a new private --out JSON file outside the book.")
    rows, owners = indexed(report)
    blocked = set(item["blocked_ids"])
    records = []
    for ref, row in rows.items():
        if owners.get(ref) != args.owner or ("eligible" in row and "owner_review" not in row["eligible"]):
            continue
        records.append(dict(id=ref, issues=row["issues"],
                            contact_restriction="restricted" if ref in blocked else row["contact_restriction"]))
    require(records, "Check the exact owner and reconcile identity and ownership in the private report.")
    hold = any(r["issues"] or r["contact_restriction"] != "not_flagged" for r in records)
    result = dict(schema="recurring-owner/1", as_of=item["as_of"], state="HOLD" if hold else "REVIEW",
                  exploratory=True, authority="none", population="UNVERIFIED", rows=len(records),
                  next="Internal review only. No signoff or contact.")
    write(args.out, dict(result, owner=args.owner, records=records))
    return result


def recurring(args):
    book = private(args.book)
    if args.verify:
        require(not args.confirm_reorder and all(x is None for x in (args.file, args.config, args.plan, args.as_of, args.exported_on)),
                "Use --verify with just the book or add --owner and --out.")
        prior, _, _ = ledger(book)
        require(prior, "No recurring reviews in this book.")
        if args.owner is not None or args.out:
            return owner_view(args, prior, decode(read(book / prior["revision"] / "report.json")))
        return summary(prior)

    require(args.file and args.config and args.owner is None and not args.out,
            "Supply the raw file, --config, --as-of and --exported-on. Use --verify for owner views.")
    cut = calendar(args.as_of)
    require(calendar(args.exported_on) == cut, "Use a fresh source snapshot dated exactly at the cut.")
    prior, parent, seen = ledger(book) if book.exists() else (None, None, set())
    require(not prior or cut >= prior["as_of"], "Use a later reporting date.")
    config_data = read(args.config)
    config = settings(config_data, cut, prior)
    plan = read(args.plan) if args.plan else None
    plan_hash = digest(plan) if plan is not None else None
    if prior:
        old = decode(read(book / prior["revision"] / "config.json"))
        require(all(config[k] == old[k] for k in ("scope", "workflow", "headers", "layout"))
                and plan_hash == prior["plan_sha256"], "Scope, workflow, schema or plan changed. Review separately.")
    data = read(args.file)
    raw_hash = digest(data)
    if prior and cut == prior["as_of"]:
        require(raw_hash == prior["input_sha256"] and digest(config_data) == prior["config_sha256"],
                "A different review already exists for this date. Preserve the original cut.")
        return summary(prior)
    row_hash = fingerprint(data, config, plan, args.confirm_reorder)
    require(raw_hash not in seen and row_hash not in seen, "Previously recorded input. Check the source snapshot.")
    revision = f"{(int(prior['revision']) if prior else 0) + 1:06d}"
    with TemporaryDirectory(dir=book.parent) as tmp:
        folder = Path(tmp) / revision
        folder.mkdir(mode=0o700)
        write(folder / "config.json", config_data)
        if plan is not None:
            write(folder / "plan.json", plan)
        dest = folder / "report.json"
        engine = ENGINES[config["workflow"]]
        engine(Namespace(file=args.file, as_of=cut, out=dest, owner=None, plan=folder / "plan.json" if plan else None))
        payload = read(dest)
        report = decode(payload)
        require(report["input_sha256"] == raw_hash and report.get("plan_sha256") == plan_hash,
                "Source changed during review. Retry with stable inputs.")
        before = decode(read(book / prior["revision"] / "report.json")) if prior else None
        tracking = compare(report, before, prior)
        hold = any(tracking[k] for k in ("active", "retained_blocks", "absent_ids", "unknown_restrictions"))
        item = dict(schema="recurring-review/1", parent=parent, revision=revision, workflow=config["workflow"],
                    version=config["version"], config_sha256=digest(config_data), plan_sha256=plan_hash,
                    input_sha256=raw_hash, rows_sha256=row_hash, report_sha256=digest(payload),
                    as_of=cut, exported_on=args.exported_on, rows=report["rows"], exploratory=True,
                    confirmed_reorder=args.confirm_reorder,
                    population="UNVERIFIED", authority="none", state="HOLD" if hold else report["state"], **tracking)
        write(folder / "review.json", item)
        write(folder / "digest.txt", (digest(read(folder / "review.json")) + "\n").encode())
        book.mkdir(mode=0o700, exist_ok=True)
        folder.rename(book / revision)
    return summary(item)
