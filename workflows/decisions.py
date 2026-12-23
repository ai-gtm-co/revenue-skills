"""Record operator decisions without granting authority to perform an action."""
from collections import Counter
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from local_paths import local_path
from ops_io import csv_bytes, decode, digest, parse, private, read, require, write
from seller import instant
from suite import binding

NEXT = {"PROPOSED": {"ACCEPTED", "REJECTED"}, "REOPENED": {"ACCEPTED", "REJECTED"},
        "ACCEPTED": {"COMPLETED", "REJECTED"}, "COMPLETED": {"REOPENED"}, "REJECTED": {"REOPENED"}}
UPDATE = ["proposal_id", "revision", "status", "reviewer", "at", "evidence"]


def register(commands):
    cmd = commands.add_parser("decisions", help="Record proposed, accepted, rejected, completed and reopened actions")
    cmd.add_argument("folder", type=local_path)
    cmd.add_argument("--scope", required=True, help="Stable private book ID across cuts")
    cmd.add_argument("--owner")
    for name in ("previous", "updates", "changes", "out"):
        cmd.add_argument("--" + name, type=local_path, required=name == "out")


def book(folder):
    data = read(folder / "history.json")
    require(digest(data) == read(folder / "digest.txt").decode().strip(), "Changed decision history.")
    value = decode(data)
    require(value["schema"] == "decisions/1", "Check decision history version.")
    return value, digest(data)


def attach(folder, workspace, owner, rows):
    history, _ = book(folder)
    current = {k: v for k, v in history["items"].items() if v["present"]}
    require(history["workspace"] == binding(workspace) and history["owner"] == owner and
            {v["proposal_id"]: v["revision"] for v in rows} == {k: v["revision"] for k, v in current.items()},
            "Use matching decisions, seller and change list for this workspace.")
    for row in rows:
        status = current[row["proposal_id"]]["status"]
        row["decision"] = status
        if status in ("REJECTED", "COMPLETED"):
            row.update(status="HOLD", blocked_by="Decision recorded as " + status.lower() + ". Reopen before reuse.")
    return history


def save(args, graph, proposals):
    dest = private(args.out)
    require(re.fullmatch(r"[A-Za-z0-9][\w.-]{0,80}", args.scope) and not dest.exists() and
            (not args.previous or not dest.is_relative_to(args.previous)), "Use a book ID and a new sibling folder.")
    items, events, parent = {}, [], None
    cut = graph["at"]
    require(not args.updates or args.previous, "Use --previous with the book that supplied the updates.")
    if args.previous:
        prior, parent = book(args.previous)
        require(prior["scope"] == args.scope and prior["owner"] == args.owner and instant(prior["at"]) <= instant(cut),
                "Keep the same book and seller and use a current cut.")
        items, events = prior["items"], prior["events"]
        if binding(args.folder) != prior["workspace"]:
            require(instant(prior["at"]) < instant(cut) and
                    all(not v.get("updated") or instant(v["updated"]) <= instant(cut) for v in items.values()),
                    "Use the original workspace or a later cut that includes the latest review time.")
    seen = set()
    for proposal in proposals:
        key = proposal["proposal_id"]
        seen.add(key)
        old = items.get(key)
        # Older books carry only a strict revision. Preserve them on an exact match.
        same = old and (old["revision"] == proposal["revision"] or
                        old.get("substance") and old["substance"] == proposal.get("substance"))
        changed = old and (not same or not old["present"])
        status = "REOPENED" if changed else old["status"] if old else "PROPOSED"
        if not old or changed:
            events.append(dict(proposal_id=key, revision=proposal["revision"], status=status, at=cut,
                               cause="new" if not old else "returned" if not old["present"] else "revised"))
        items[key] = dict(revision=proposal["revision"], substance=proposal.get("substance"),
                          kind=proposal["kind"], record=proposal["record"],
                          owner=proposal["owner"], due=proposal["due"], status=status, present=True,
                          held=proposal["status"] == "HOLD", first_seen=old["first_seen"] if old else cut,
                          last_seen=cut, updated=old.get("updated") if old else None)
    for key in items.keys() - seen:
        item = items[key]
        if item["present"]:
            events.append(dict(proposal_id=key, revision=item["revision"], status="MISSING", at=cut))
            item["present"] = False
    if args.updates:
        headers, rows, _ = parse(read(args.updates))
        require(headers == UPDATE, "Use the update template as supplied.")
        for n, (key, rev, status, reviewer, at, evidence) in enumerate(rows, 2):
            if not any((status, reviewer, at, evidence)):
                continue
            item = items.get(key)
            require(item and item["present"] and item["revision"] == rev and status in NEXT[item["status"]],
                    f"Unknown, stale or out-of-order decision at row {n}.")
            require(not item["held"] or status in ("REJECTED", "REOPENED"), f"Held decision at row {n}.")
            require(all(re.fullmatch(r"[A-Za-z0-9][\w./-]{0,95}", v) for v in (reviewer, evidence)) and
                    instant(at) >= instant(cut) and (not item["updated"] or instant(at) > instant(item["updated"])),
                    f"Supply a reviewer, later timestamp and evidence reference at row {n}.")
            item.update(status=status, updated=at)
            events.append(dict(zip(UPDATE, [key, rev, status, reviewer, at, evidence])))
    summary = dict(schema="decisions/1", scope=args.scope, owner=args.owner, workspace=binding(args.folder),
                   at=cut, parent=parent, authority="none", counts=dict(Counter(x["status"] for x in items.values())),
                   missing=sum(not x["present"] for x in items.values()))
    fields = ["record", "kind", "owner", "due", "status", "present", "held", "first_seen", "last_seen", "revision"]
    with TemporaryDirectory(dir=dest.parent) as tmp:
        folder = Path(tmp) / "decisions"
        folder.mkdir(mode=0o700)
        write(folder / "history.json", dict(summary, items=items, events=events))
        write(folder / "digest.txt", (digest(read(folder / "history.json")) + "\n").encode())
        write(folder / "register.csv", csv_bytes(["proposal_id", *fields],
              [[key, *[v[f] for f in fields]] for key, v in items.items()]))
        write(folder / "updates.csv", csv_bytes(UPDATE,
              [[k, items[k]["revision"], "", "", "", ""] for k in sorted(seen)]))
        folder.rename(dest)
    held = any(x["held"] and x["present"] for x in items.values())
    return dict(state="HOLD" if held or summary["missing"] or graph["issues"] else "REVIEW",
                counts=summary["counts"], missing=summary["missing"], authority="none")
