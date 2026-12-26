"""Compare checked workspace proposals and project the current handoff before rendering."""
from argparse import ArgumentTypeError
from pathlib import Path

import decisions
from decision_desk import prepare
from local_paths import local_path
from ops_io import Stop, decode, private, read, require, write
from seller import instant
from workspace import load


def local(path):
    try:
        require(not str(path).startswith(("//", "\\\\")) and ":" not in str(path)[len(path.drive):],
                "Use local paths without alternate streams.")
        return local_path(path)
    except ArgumentTypeError:
        raise Stop("Use local paths without links.") from None


def inputs(index):
    doc = decode(read(index))
    require(set(doc) == {"schema", "cuts"} and doc["schema"] == "desk-cuts/1"
            and isinstance(doc["cuts"], list) and 1 <= len(doc["cuts"]) <= 25,
            "Supply one to 25 ordered workspace cuts.")
    for cut in doc["cuts"]:
        require(isinstance(cut, dict) and "workspace" in cut
                and set(cut) <= {"workspace", "decisions", "changes", "as_of"},
                "Check the fields for each close.")
        paths = {}
        for key in ("workspace", "decisions", "changes"):
            if key in cut:
                value = cut[key]
                require(isinstance(value, str) and value and not Path(value).anchor
                        and ".." not in Path(value).parts, "Use relative paths inside the close folder.")
                paths[key] = local(index.parent / value)
        require("as_of" not in cut or isinstance(cut["as_of"], str), "Supply a timestamp with a UTC offset.")
        yield paths, cut.get("as_of")


def check_book(folder, workspace, proposals, at, as_of):
    # attach verifies the book digest, workspace binding, team scope and every proposal revision.
    history = decisions.attach(folder, workspace, None, proposals)
    require(history["at"] == at and history["authority"] == "none"
            and all(instant(e["at"]) <= instant(as_of) for e in history["events"]),
            "Use the matching decisions and an as-of time covering every recorded decision.")
    for p in proposals:
        item = history["items"][p["proposal_id"]]
        require(p["decision"] in decisions.NEXT and item["last_seen"] == at and
                all(item[k] == p[k] for k in ("owner", "record", "kind", "due")),
                "Check the original decision register.")
    return history


def deadline(proposal, record):
    if record.get("due_at"):
        return "Due", record["due_at"]
    if proposal["table"] == "deals":
        if proposal["due"] and proposal["due"] == record.get("close_date"):
            return "Deal close", proposal["due"]
        if record.get("next_step_date"):
            return "Next step", record["next_step_date"]
        if record.get("close_date"):
            return "Deal close", record["close_date"]
        # A stale-activity task uses the last interaction as its ranking date.
        return None, None
    return ("Due", proposal["due"]) if proposal["due"] else (None, None)


def observe(p, graph, old, ever_held, first):
    terminal = p.get("decision") in ("REJECTED", "COMPLETED")
    held = p["status"] == "HOLD" and not terminal
    prior = old if old and old["state"] != "MISSING" else None
    state = p["decision"] if terminal else "HOLD" if held else "REVIEW"
    since = None
    changes = []
    if held:
        if prior and prior["state"] == "HOLD":
            since = prior["since"]
            changes.append("Continuing hold")
        else:
            since = graph["at"]
            changes.append("Reopened hold" if ever_held else "First observed hold" if first else "New hold")
    elif prior and prior["state"] == "HOLD":
        changes.append("Hold ended")
    if old and not prior:
        changes.append("Returned")
    elif not old and not held:
        changes.append("First observed" if first else "Added")
    transfer = bool(prior and prior["owner"] != p["owner"])
    if transfer:
        changes.append("Transferred")
    if prior and prior["decision"] != p.get("decision"):
        changes.append("Decision changed")
    if prior and prior["substance"] != p["substance"]:
        changes.append("Evidence changed")
    record = graph["records"][p["table"]][p["record"]]
    label, due = deadline(p, record)
    source, source_table = record["source"], p["table"]
    if p["kind"] == "suppress" and record.get("restriction_sources"):
        restriction = record["restriction_sources"][0]
        linked = graph["records"][restriction["table"]].get(restriction["record"])
        # A restriction can propagate from a quarantined record outside the seller's scope.
        # Only cite its row when ownership and the exact source coordinate both resolve.
        if linked and linked.get("owner") == p["owner"] and linked["source"] == restriction["source"]:
            source, source_table = linked["source"], restriction["table"]
    require(type(source["row"]) is int and source["row"] >= 2, "Check the original source position.")
    return dict(proposal_id=p["proposal_id"], table=p["table"], record=p["record"], kind=p["kind"],
                field=p["field"], owner=p["owner"], previous_owner=prior["owner"] if transfer else None,
                state=state, decision=p.get("decision"), since=since, observed=graph["at"],
                changes=changes or ["Unchanged"], deadline=due, deadline_kind=label,
                source=source, source_table=source_table, substance=p["substance"],
                action=p["blocked_by"] or (p["after"] if p["kind"] == "task" else
                                           "Review the proposed edit." if p["kind"] == "change" else p["reason"]))


def project(row, owner, as_of):
    # Allowlist current work only. Never serialize prior snapshots, notes, related records or links.
    result = {k: row[k] for k in ("proposal_id", "table", "record", "kind", "field", "owner", "state",
                                  "decision", "since", "observed", "changes", "deadline", "deadline_kind", "action")}
    source = row["source"]
    name = source["file"]
    if owner is None:
        result["previous_owner"] = row["previous_owner"]
    elif name not in {row["source_table"] + ".csv", "opportunities.csv", "people.csv"}:
        # Custom paths can contain private team or seller labels.
        name = row["source_table"] + " export"
    result["source"] = dict(file=name, row=source["row"])
    result["age_days"] = (instant(as_of) - instant(row["since"])).days if row["since"] else None
    return result


def order(row):
    rank = {"HOLD": 0, "MISSING": 1, "REVIEW": 2, "REJECTED": 3, "COMPLETED": 3}
    return rank[row["state"]], instant(row["since"] or row["observed"]), row["record"], row["proposal_id"]


def generate(index, owner, out, slots=None):
    index = local(index)
    require(slots is None or 0 <= slots <= 16, "Choose zero to 16 meeting slots.")
    if out:
        out = private(local(out))
        require(out.suffix.lower() == ".html", "Choose a new private HTML file.")
    previous, ever_held = {}, set()
    at = as_of = book = None
    coverage = False
    for paths, time in inputs(index):
        folder = paths["workspace"]
        require(not out or not any(out.is_relative_to(p) for p in paths.values()),
                "Keep the handoff outside evidence folders.")
        graph = load(folder)
        first = at is None
        prior_at, at = at, graph["at"]
        require(first or instant(as_of) < instant(at), "Use distinct workspaces in increasing cutoff order.")
        as_of = time if time is not None else at
        require(instant(at) <= instant(as_of), "Use an as-of time at or after the workspace cutoff.")
        if first:
            policy = graph.get("policy")
        require(graph.get("policy") == policy, "Compare cuts under one operating policy.")
        coverage |= bool(graph["issues"])
        _, _, proposals = prepare(graph, folder, None, paths.get("changes"))
        require(first or ("decisions" in paths) == (book is not None),
                "Use team decision books throughout or compare workspace proposals alone.")
        if "decisions" in paths:
            history = check_book(paths["decisions"], folder, proposals, at, as_of)
            require(not book or (book["scope"] == history["scope"]
                                 and history["events"][:len(book["events"])] == book["events"]),
                    "Use successive cuts of the same team decision history.")
            book = history
        current = {}
        for proposal in proposals:
            key = proposal["proposal_id"]
            row = observe(proposal, graph, previous.get(key), key in ever_held, first)
            if row["state"] == "HOLD":
                ever_held.add(key)
            current[key] = row
        for key in previous.keys() - current.keys():
            old = previous[key]
            if old["state"] in ("HOLD", "MISSING"):
                current[key] = dict(old, state="MISSING", since=None, previous_owner=None,
                                    changes=["Missing hold"] if old["state"] == "HOLD" else ["Still missing"],
                                    action="Reconcile the last observation. Resolution is unconfirmed.")
        previous = current

    if owner is not None:
        require(owner and any(r.get("owner") == owner for t in graph["records"].values() for r in t.values()),
                "Choose an exact current seller ID.")
    rows = []
    for row in current.values():
        if owner is not None:
            if row["state"] == "MISSING" or row["owner"] != owner:
                continue
            # Shared contact restrictions use a team queue, never a seller ID.
            if row["table"] == "contacts" and owner == "permissions desk":
                continue
        rows.append(project(row, owner, as_of))
    rows.sort(key=order)
    holds = sum(r["state"] == "HOLD" for r in rows)
    if slots is not None:
        for n, row in enumerate(rows, 1):
            row["slot"] = n if n <= slots and row["state"] not in ("REJECTED", "COMPLETED") else None
    blocked = coverage or any(r["state"] != "REVIEW" for r in rows)
    report = dict(schema="close-handoff/1", state="HOLD" if blocked else "REVIEW", authority="none",
                  external_actions=0, owner=owner, at=at, prior=prior_at, as_of=as_of, coverage_warning=coverage,
                  decisions=book is not None, holds=holds, slots=slots, topics=rows)
    if out:
        from close_page import page
        write(out, page(report).encode())
    return report
