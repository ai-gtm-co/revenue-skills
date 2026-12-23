"""Prepare review-only changes with stable keys, explicit preconditions and evidence."""
from collections import defaultdict
from datetime import date
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from ops_io import csv_bytes, decode, digest, parse, private, read, require, write
from seller import IDS, brief, instant

COLUMNS = ["proposal_id", "revision", "status", "kind", "owner", "table", "record", "field",
           "before", "expected", "after", "due", "reason", "evidence", "authority"]
OUTPUTS = {"task": "tasks.csv", "change": "crm-changes.csv", "suppress": "suppressions.csv",
           "approval": "approval-requests.csv"}
CHANGE_FIELDS = ["deal_id", "field", "expected", "proposed", "reason"]


def fingerprint(value):
    return digest(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())


def substance(value):
    """Ignore row positions in the decision book. Selection revisions stay byte-sensitive."""
    if isinstance(value, dict):
        return {k: substance(v) for k, v in value.items() if k not in ("row", "link_row")}
    if isinstance(value, list):
        return [substance(v) for v in value]
    return value


def agenda(graph, owner):
    """Rank one owner's visible records at a time. Keep every row for the review packet."""
    grouped = defaultdict(lambda: {table: {} for table in IDS})
    for table, records in graph["records"].items():
        for key, row in records.items():
            user = row.get("owner")
            if user and (not owner or owner == user):
                grouped[user][table][key] = row
    result = []
    for user, records in sorted(grouped.items()):
        view = brief(dict(graph, records=records), user, 100, True, full=True)
        result.extend(dict(item, owner=user) for item in view["meetings"] + view["priorities"])
    return sorted(result, key=lambda r: (r["priority"], r["due"] or "9999", r["owner"], r["record"]))


def propose(graph, work, owner, changes):
    records, drafts, seen = graph["records"], [], set()

    def add(kind, table, record, field, before, after, why, due="", block="", evidence=None, actor=None):
        ref = record[IDS[table]]
        assigned = actor or record.get("owner", "")
        key = fingerprint([kind, table, ref, field, after, due])
        if key in seen:
            return
        seen.add(key)
        if graph["issues"]:
            block = block or "Resolve coverage issues in this workspace."
        if not assigned:
            block = block or "Assign a responsible reviewer."
        src = record["source"]
        if kind == "suppress" and record.get("restriction_sources"):
            src = record["restriction_sources"][0]["source"]
        item = dict(proposal_id=key, status="HOLD" if block else "DRAFT", kind=kind, owner=assigned,
                    table=table, record=ref, field=field, before=before, after=after, due=due or "",
                    reason=why, evidence=f"{src['file']} · row {src['row']}", authority="none", blocked_by=block,
                    account=record.get("account_id"), deal=record.get("deal_id"),
                    expected=evidence["expected"] if kind == "change" else "")
        dependencies = [records[k].get(record.get(IDS[k])) for k in ("deals", "accounts", "contacts")]
        meaning = fingerprint(substance([dict(item, evidence=src["file"]), record, dependencies, evidence]))
        item["revision"] = fingerprint([item, record, dependencies, evidence])
        item["substance"] = meaning
        drafts.append(item)

    for item in work:
        row = records[item["table"]][item["record"]]
        # No outbound task for a restricted contact, even when another signal is urgent.
        if item["contact_restriction"] == "true":
            continue
        add("task", item["table"], row, "internal_review", "", item["action"], item["reason"], item["due"])

    assigned = defaultdict(set)
    for table in ("deals", "activities", "leads"):
        for row in records[table].values():
            if row.get("contact_id") and row.get("owner"):
                assigned[row["contact_id"]].add(row["owner"])
            if owner and row.get("owner") != owner:
                continue
            if row.get("do_not_contact") == "true" and not row.get("contact_id"):
                add("suppress", table, row, "outbound_eligibility", "restricted", "suppress",
                    "Verify this record is absent from active outbound audiences.")
    for key, row in records["contacts"].items():
        if (row.get("do_not_contact") != "true" and row.get("contact_restriction") != "true"
                or owner and owner not in assigned[key]):
            continue
        reviewer = owner or (next(iter(assigned[key])) if len(assigned[key]) == 1 else "permissions desk")
        add("suppress", "contacts", row, "outbound_eligibility", "restricted", "suppress",
            "Reconcile this recorded restriction with active sequences and audience membership.", actor=reviewer)

    for table, rows in records.items():
        for row in rows.values():
            if row.get("finished") or owner and row.get("owner") != owner:
                continue
            if row.get("approval_review"):
                add("approval", table, row, "policy_review", "", row["approval_policy"]["revision"],
                    row["approval_review"], evidence=row["approval_policy"])
            for link in row.get("workflow_links", []):
                if link["tool"] in ("deal-desk", "approval-graph"):
                    add("approval", table, row, "review_request", "", link["reference"],
                        "Verify current terms, dependencies and reviewer authority.", evidence=link)

    if changes:
        headers, rows, _ = parse(read(changes))
        require(headers == CHANGE_FIELDS and rows, "Use the change template with a nonempty edit list.")
        edits = set()
        for n, (key, field, expected, proposed, reason) in enumerate(rows, 2):
            deal = records["deals"].get(key)
            require(deal and (not owner or owner == deal.get("owner")), f"Unresolved or out-of-scope edit at row {n}.")
            require((key, field) not in edits and field in ("owner", "close_date", "next_step_date"),
                    f"Repeated or unsupported edit at row {n}.")
            edits.add((key, field))
            require(proposed and proposed != expected and 0 < len(reason.strip()) <= 200 and reason.isprintable(),
                    f"Supply a distinct proposed value and a short reason at row {n}.")
            if field == "owner":
                require(re.fullmatch(r"[A-Za-z0-9][\w.-]{0,95}", proposed), f"Use a stable owner ID at row {n}.")
            else:
                require(date.fromisoformat(proposed).isoformat() == proposed, f"Use an ISO date at row {n}.")
            block = ""
            if field not in deal:
                block = "The source did not supply a current value. Verify it before preparing a change."
            elif deal[field] != expected:
                block = "The expected field value no longer matches the export."
            elif deal["finished"]:
                block = "The opportunity is already closed."
            elif deal.get("approval_review"):
                block = deal["approval_review"]
            elif deal.get("contact_restriction") == "true":
                block = "Review the contact restriction before changing this record."
            elif field != "owner" and proposed < graph["at"][:10]:
                block = "The proposed date has already passed."
            add("change", "deals", deal, field, deal.get(field, ""), proposed, reason, block=block,
                evidence={"expected": expected})
    return drafts


def selected(rows, path, cut, *, owner=None, scope=None):
    if not path:
        return rows
    doc = decode(read(path))
    require(doc["schema"] == "desk-selection/1" and doc["items"], "Choose a nonempty desk selection.")
    require("owner" not in doc or doc["owner"] == owner, "Use the same seller scope as the selection.")
    require(not doc.get("book") or doc["book"] == scope, "Recheck this selection with its decision book.")
    require(instant(doc["cut"]) <= instant(cut), "Recheck the selection against a current or later workspace.")
    ids = {p["proposal_id"]: p["revision"] for p in doc["items"]}
    require(len(ids) == len(doc["items"]), "Duplicate proposal IDs.")
    picked = [r for r in rows if r["proposal_id"] in ids]
    require(len(picked) == len(ids) and all(r["status"] == "DRAFT" and r["revision"] == ids[r["proposal_id"]]
                                           for r in picked),
            "A selected item is missing, held or changed. Regenerate the desk and review the selection again.")
    return picked


def export(graph, rows, args):
    dest = private(args.out)
    require(dest.parent.is_dir() and not dest.exists() and not dest.is_relative_to(args.folder),
            "Choose a new private folder outside the input workspace.")
    rows = selected(rows, args.selection, graph["at"], owner=args.owner, scope=getattr(args, "book_scope", None))
    batches = {path: [] for path in [*OUTPUTS.values(), "holds.csv"]}
    for item in rows:
        filename = "holds.csv" if item["status"] == "HOLD" else OUTPUTS[item["kind"]]
        batches[filename].append(item)
    state = "HOLD" if graph["issues"] or batches["holds.csv"] else "REVIEW"
    report = dict(schema="action-proposals/1", state=state, cut=graph["at"], authority="none", owner=args.owner,
                  issues=graph["issues"], counts={k: len(v) for k, v in batches.items()}, external_actions=0)
    with TemporaryDirectory(dir=dest.parent) as tmp:
        folder = Path(tmp) / "drafts"
        folder.mkdir(mode=0o700)
        for name, items in batches.items():
            columns = COLUMNS + (["blocked_by"] if name == "holds.csv" else [])
            write(folder / name, csv_bytes(columns, [[x[k] for k in columns] for x in items]))
        write(folder / "review.json", dict(report, proposals=rows))
        folder.rename(dest)
    return report
