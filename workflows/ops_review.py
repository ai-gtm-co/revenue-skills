"""Maintain a local worklist across checked cuts and bind evidence to route results."""
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

import connect
import operate
from exports import TYPED, assemble
from library import INVENTORY, checked, plain, rt
from ops_io import ROOT, csv_bytes, decode, digest, parse, private, read, require, write

ACTIONS = {
    "IDENTITY": "Compare the duplicate group against the external account key before merging.",
    "COLLISION": "Verify both source identities with the steward and correct the crosswalk.",
    "COVERAGE": "Check the assigned owner against the active territory roster.",
    "COMPLETE": "Retrieve the missing account fields from the system of record.",
    "FRESH": "Refresh stale account attributes and record their observation date.",
    "VERSION_CONFLICT": "Re-export the target version before preparing a change.",
    "OPEN_OVERDUE": "Check the human reply log and assign the on-duty responder.",
    "NEXT_STEP": "Confirm the next dated buyer commitment with the opportunity owner.",
    "CLOSE_RISK": "Verify the buyer's decision date and update the forecast review.",
    "MISSING_PROOF": "Request dated evidence for the stage exit criteria.",
    "LEAKAGE": "Rebuild the prediction using only information available at scoring time.",
    "MISSING_ACTUAL": "Request the outcome and its first recorded date.",
    "TERRITORY_GAP": "Ask routing operations to verify coverage and available fallback capacity.",
}
COLUMNS = ["id", "state", "owner", "due", "overdue", "first_seen", "last_seen", "reasons", "action"]


def assignments(path):
    result = {}
    if path:
        headers, rows, _ = parse(read(path))
        require(headers == ["id", "owner", "due"], "Use assignment columns id,owner,due in order.")
        for ref, owner, due in rows:
            require(ref and ref not in result and owner.strip() and date.fromisoformat(due).isoformat() == due,
                    "Use distinct IDs, owners and ISO due dates.")
            result[ref] = owner, due
    return result


def ledger(book):
    previous, entries = None, []
    for i, folder in enumerate(sorted(book.iterdir()), 1):
        require(folder.name == f"{i:06d}" and folder.resolve() == folder, "Unexpected entry in review book.")
        payload = read(folder / "review.json")
        item = decode(payload)
        require(item["parent"] == previous and digest(read(folder / "queue.csv")) == item["queue_sha256"]
                and digest(payload) == read(folder / "digest.txt").decode().strip(),
                "Review history changed. Recover the original files.")
        previous = digest(payload)
        entries.append(item)
    return entries, previous


def compare(now, prior, assigned, days):
    observed = set(now["_keys"])
    flagged = {row["id"]: sorted(set(row["reasons"])) for row in now["records_due"]}
    require(len(flagged) == len(now["records_due"]) and len(observed) == len(now["_keys"]),
            "Resolve duplicate record keys before tracking history.")
    old = {item["id"]: item for item in prior["open"]} if prior else {}
    closed = set(prior["cleared"]) if prior else set()
    today = date.fromisoformat(now["date"])
    default_due = (today + timedelta(days=days)).isoformat()
    active, changes = [], []
    for ref in sorted(flagged.keys() | old.keys()):
        before = old.get(ref, {})
        prior_reasons = before.get("reasons", [])
        missing = ref not in observed
        reasons = flagged.get(ref, prior_reasons if missing else [])
        if missing:
            state = "MISSING"
        elif not reasons:
            state = "CLEARED"
            closed.add(ref)
        elif not before:
            state = "REOPENED" if ref in closed else "NEW"
            closed.discard(ref)
        elif before["state"] == "MISSING":
            state = "RETURNED"
        elif set(reasons) < set(prior_reasons):
            state = "IMPROVED"
        elif reasons != prior_reasons:
            state = "CHANGED"
        else:
            state = "ONGOING"
        changes.append(dict(id=ref, state=state, added=sorted(set(reasons) - set(prior_reasons)),
                            removed=sorted(set(prior_reasons) - set(reasons))))
        if state == "CLEARED":
            continue
        owner, due = assigned.get(ref, (before.get("owner", now["owner"]), before.get("due", default_due)))
        action = " ".join(dict.fromkeys(ACTIONS.get(k, now["next"]) for k in reasons))
        if missing:
            action = "Reconcile the missing ID against the source and membership register before closing."
        active.append(dict(id=ref, state=state, owner=owner, due=due, overdue=due < now["date"],
                           first_seen=before.get("first_seen", now["date"]),
                           last_seen=before["last_seen"] if missing else now["date"], reasons=reasons, action=action))
    require(assigned.keys() <= {row["id"] for row in active}, "An assignment refers to an ID outside this queue.")
    active.sort(key=lambda item: (item["due"], item["owner"], item["id"]))
    return active, sorted(closed), changes


def summary(entry):
    return dict(cut=entry["date"], state=entry["state"], open=len(entry["open"]),
                overdue=sum(x["overdue"] for x in entry["open"]), next=entry["next"],
                changes=dict(Counter(c["state"] for c in entry["changes"])))


def review(args):
    slug = "gtm-" + args.skill.removeprefix("gtm-")
    require(slug in TYPED and bool(args.tables) == bool(args.register) and 0 <= args.due_days <= 365,
            "Use a typed skill, pair --tables with --register and check --due-days.")
    if args.demo:
        source = ROOT / "skills" / slug / "examples" / (args.demo + ".json")
        checked(source, INVENTORY["units"][slug]["files"])
        packet = rt.load(source)
    elif args.tables:
        packet = assemble(slug, args.tables, args.register)
    else:
        packet = rt.load(plain(args.input))
    now = operate.versioned(slug, packet, [])
    if now["population"] != "CHECKED" or now["state"] not in ("REVIEW", "HOLD"):
        return dict(state="UNVERIFIED", next="Reconcile the population. History was left unchanged.")
    scope = [slug, now["scope"], now["currency"], bool(args.demo)]
    book = private(args.book)
    book.mkdir(mode=0o700, exist_ok=True)
    entries, parent = ledger(book)
    prior = entries[-1] if entries else None
    if prior:
        require(scope == prior["scope"] and prior["date"] <= now["date"], "Use the same scope and a current cut.")
        require(now["input_digest"] != prior["input_sha256"], "Unchanged input. Use history to read the last cut.")
    active, closed, changes = compare(now, prior, assignments(args.assign), args.due_days)
    rows = [[r[k] if k != "reasons" else " ".join(r[k]) for k in COLUMNS] for r in active]
    queue = csv_bytes(COLUMNS, rows)
    item = dict(schema="operations-review/1", scope=scope, parent=parent, date=now["date"],
                input_sha256=now["input_digest"], queue_sha256=digest(queue), issues=now["issues"],
                state="HOLD" if active else now["state"], native_state=now["state"], next=now["next"],
                open=active, cleared=closed, changes=changes)
    if any(row["state"] == "MISSING" for row in active):
        item["next"] = "Reconcile missing records before closing outstanding work."
    number = f"{len(entries) + 1:06d}"
    with TemporaryDirectory(dir=book.parent) as tmp:
        folder = Path(tmp) / number
        folder.mkdir(mode=0o700)
        write(folder / "queue.csv", queue)
        write(folder / "review.json", item)
        head = digest(read(folder / "review.json"))
        write(folder / "digest.txt", (head + "\n").encode())
        folder.rename(book / number)
    return dict(summary(item), revision=number, digest=head)


def history(args):
    entries, head = ledger(private(args.book))
    require(entries, "No reviews in this book.")
    return dict(state=entries[-1]["state"], history=[summary(entry) for entry in entries], digest=head)


def inventory(folder):
    files = {}
    for p in sorted(folder.rglob("*")):
        require(p == p.resolve() and not p.is_symlink(), "Keep links outside the evidence packet.")
        if p.is_file():
            require(len(files) < 256, "Too many evidence files.")
            files[p.relative_to(folder).as_posix()] = digest(read(p))
    require(files, "Select a populated route folder.")
    return files


def binding(folder):
    base = folder / "approval-graph"
    queue, register, decision = (decode(read(base / name)) for name in ("queue.json", "register.json", "readback.json"))
    receipt = decision["receipt"]
    matches = [r for r in queue["items"] if r["reference"] == receipt["reference"]]
    require(queue["snapshot"] == register["snapshot"] == receipt["snapshot"] and len(matches) == 1
            and all(matches[0][k] == receipt[k] for k in ("owner", "due", "reason")),
            "Reconcile the snapshot, record, reason, owner and deadline before handing off.")
    return {k: receipt[k] for k in ("snapshot", "reference", "owner", "due", "decision", "event")}


def evidence(args):
    """Run native checks and bind each result to one complete input inventory."""
    require(not args.out or not args.out.is_relative_to(args.folder), "Keep the manifest outside the input folder.")
    sources = inventory(args.folder)
    prior = decode(read(args.verify)) if args.verify else None
    if prior is not None:
        require(prior["schema"] == "route-evidence/1" and prior["route"] == args.route
                and prior["inputs"] == sources, "Evidence changed. Prepare a new review.")
    record = binding(args.folder) if args.route in ("inbound", "correction") else None
    result = connect.review(args.tools_dir, args.route, args.folder)
    require(sources == inventory(args.folder), "Evidence changed during the review.")
    if args.route == "correction" and "provenance.json" in sources:
        origin = decode(read(args.folder / "provenance.json"))
        require(origin["record"] == record and origin["authority"] == "none", "Check the original inbound decision.")
        if origin["inbound_state"] == "HOLD" and result["state"] == "REVIEW":
            result.update(state="HOLD", next="Reconcile the outstanding inbound hold before proceeding.")
    steps = [dict(tool=row["tool"], state=row["state"], result_sha256=operate.fingerprint(row))
             for row in result["steps"]]
    manifest = dict(schema="route-evidence/1", route=args.route, inputs=sources, record=record,
                    steps=steps, pending=result["pending"], actions=result["actions"],
                    state=result["state"], authority="none")
    if prior is not None:
        require(manifest == prior, "Review output changed. Compare tool versions and the evidence.")
    if args.out:
        write(args.out, manifest)
    return dict(state=result["state"], steps=len(steps), pending=len(result["pending"]),
                verified=prior is not None, next=result["next"])


def carry(args):
    """Carry a bound inbound decision into the native correction route without re-keying."""
    prior = decode(read(args.manifest))
    require(prior["schema"] == "route-evidence/1" and prior["route"] == "inbound"
            and prior["state"] in ("HOLD", "REVIEW") and not prior["pending"],
            "Use a complete inbound review. A hold is never permission to apply a change.")
    args.route, args.verify = "inbound", args.manifest
    dest, args.out = private(args.out), None
    evidence(args)
    require(args.at and args.slots > 0, "Supply a review timestamp and positive capacity.")
    require(not dest.exists() and not dest.is_relative_to(args.folder), "Choose a new sibling folder.")
    with TemporaryDirectory(dir=dest.parent) as tmp:
        folder = Path(tmp) / "packet"
        base = folder / "approval-graph"
        base.mkdir(parents=True, mode=0o700)
        for name in connect.SHARED["approval-graph"]:
            src = "approval-graph/" + name
            data = read(args.folder / src)
            require(digest(data) == prior["inputs"][src], "Decision changed. Review it again.")
            write(base / name, data)
        controls = {k: {} for k in connect.ROUTES["correction"]}
        controls["deal-triage"] = {"at": args.at, "slots": args.slots}
        write(folder / "controls.json", controls)
        result = connect.review(args.tools_dir, "correction", folder)
        require(result["state"] in ("HOLD", "REVIEW") and not result["pending"], "Check correction controls.")
        write(folder / "provenance.json", dict(inbound_sha256=operate.fingerprint(prior), record=prior["record"],
                                              inbound_state=prior["state"], authority="none"))
        folder.rename(dest)
    return dict(state="HOLD" if prior["state"] == "HOLD" else result["state"],
                correction=result["state"], next="Review the correction packet and every outstanding inbound hold.")
