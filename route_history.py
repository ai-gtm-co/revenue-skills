"""Index original local reviews. Reproduce every cut before showing decision history."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import connect
from agent import EXITS, LIMIT, Parser, Problem, decode, read, record
from route_compare import SavedReview, brief, difference, replay_reviews, unverified
from route_evidence import KEY, digest
from workflows.local_paths import local_path
from workflows.ops_io import Stop, private

SCHEMA = "review-route-history/1"


def location(value):
    path = Path(value)
    if path.drive.startswith("\\\\") or (os.name == "nt" and ":" in str(path)[len(path.drive):]):
        raise Problem("PATH", "Use local files without network paths or alternate streams.")
    try:
        return local_path(path)
    except argparse.ArgumentTypeError:
        raise Problem("PATH", "Use local paths without links.") from None


def encode(rows):
    data = dict(schema=SCHEMA, cuts=rows, sha256=digest(rows))
    return (json.dumps(data, indent=2, sort_keys=True) + "\n").encode()


def load(book, create):
    try:
        private(book)
    except Stop:
        raise Problem("OUTPUT_PATH", "Keep history outside Git and the installed hub.") from None
    if book.suffix.lower() != ".json" or not book.parent.is_dir() or book.is_symlink():
        raise Problem("OUTPUT_PATH", "Choose a private JSON file in an existing directory.")
    if not book.exists():
        if create:
            return None, []
        unverified("BOOK", "Supply the original history file.")
    raw = read(book)
    rows = decode(raw)["cuts"]
    if not isinstance(rows, list) or not rows or encode(rows) != raw:
        unverified("BOOK", "History changed. Restore the original index.")
    return raw, rows


def save(book, original, rows):
    # The exclusive staging file serializes writers. Reject a concurrent append after replay.
    data = encode(rows)
    if len(data) > LIMIT:
        raise Problem("SIZE", "Start a separate history file.")
    pending = book.with_name(book.name + ".pending")
    try:
        fd = os.open(pending, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0), 0o600)
    except FileExistsError:
        unverified("BUSY", "Check for an unfinished write before adding a cut.")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        if (read(book) if book.exists() else None) != original:
            unverified("BOOK_CHANGED", "The book changed during replay. Read it again.")
        pending.replace(book)
    except BaseException:
        pending.unlink(missing_ok=True)
        raise


def evidence(cut, path, name, expected=None):
    try:
        data = read(path)
    except (Problem, OSError):
        raise Problem("INPUT_FILE", f"Restore {name} for cut {cut}.", cut=cut, file=name) from None
    if expected is not None and digest(data) != expected:
        raise Problem("STALE_RECEIPT", f"Check {name} for cut {cut}.", cut=cut, file=name)


def open_cut(row, book):
    cut = row["cut"]
    if not KEY.fullmatch(cut):
        raise Problem("CUT", "Use a short cut ID starting with a letter or digit.")
    receipt, packet = location(row["receipt"]), location(row["packet"])
    reference = location(row["reference"]) if row["reference"] is not None else None
    if book.is_relative_to(packet) or book in (receipt, reference):
        raise Problem("OUTPUT_PATH", "Keep the index separate from all evidence.")
    evidence(cut, receipt, receipt.name, row.get("receipt_sha256"))
    review = SavedReview((receipt, packet), reference)
    if review.route == "terms":
        if not reference or reference.is_relative_to(packet):
            unverified("REFERENCE_PATH", "Use --reference with a separate register for each terms cut.")
        evidence(cut, reference, reference.name, review.inputs["@reference"])
    for name, expected in review.inputs.items():
        if name == "@reference":
            continue
        # Input names originate in the supplied receipt. Never follow absolute paths or traversal.
        if not all(KEY.fullmatch(part) for part in name.split("/")):
            unverified("RECEIPT", "Check the receipt input names.")
        evidence(cut, packet / name, name, expected)
    return review


def entry(cut, review, result, versions):
    proof = result["receipt"]
    context = proof["context"]
    return dict(cut=cut, receipt=str(review.path), packet=str(review.folder),
                reference=str(review.reference) if review.reference else None,
                receipt_sha256=digest(review.raw), evidence_sha256=review.evidence,
                route=review.route, scope=context["scope"], case_id=context["case_id"],
                revision=context["revision"], state=result["state"], versions=versions)


def timeline(rows, results):
    previous, ever_held = {}, set()
    for row, result in zip(rows, results):
        events = dict(opened=[], transferred=[], closed=[], reopened=[])
        for task in result["actions"]:
            key = task["task_key"]
            old = previous.get(key, {})
            if old and old["owner"] != task["owner"]:
                events["transferred"].append(key)
            if task["state"] == "HOLD":
                if old.get("state") != "HOLD":
                    events["reopened" if key in ever_held else "opened"].append(key)
                ever_held.add(key)
            elif old.get("state") == "HOLD":
                events["closed"].append(key)
            previous[key] = task
        yield dict(cut=row["cut"], revision=row["revision"], state=row["state"],
                   evidence_sha256=row["evidence_sha256"], **events)


def main(args):
    book = location(args.book)
    base = location(args.tools_dir)
    adding = args.command == "add"
    original, rows = load(book, adding)
    paths = list(rows)
    if adding:
        paths.append(dict(cut=args.cut, receipt=args.receipt, packet=args.packet, reference=args.reference))
    reviews = [open_cut(row, book) for row in paths]
    if any(book.is_relative_to(connect.checkout(base, tool)) for tool in connect.ROUTES[reviews[0].route]):
        raise Problem("OUTPUT_PATH", "Keep history outside the installed tools.")
    if any(r.reference and r.reference.is_relative_to(other.folder) for r in reviews for other in reviews):
        unverified("REFERENCE_PATH", "Keep each independent register outside every packet.")
    results, versions = replay_reviews(base, reviews)
    verified = [entry(row["cut"], review, result, versions)
                for row, review, result in zip(paths, reviews, results)]
    labels = {row["cut"]: i for i, row in enumerate(rows)}
    editions = {row["evidence_sha256"]: row["cut"] for row in rows}
    if (digest(verified[:len(rows)]) != digest(rows) or len(editions) != len(rows)
            or len({key.casefold() for key in labels}) != len(rows)):
        unverified("BOOK", "Restore an unaltered index with distinct cuts and evidence.")
    if original is not None and read(book) != original:
        unverified("BOOK_CHANGED", "The book changed during replay. Read it again.")
    if args.command == "compare":
        if args.before not in labels or args.after not in labels:
            raise Problem("CUT", "Choose two exact cut IDs from list.")
        return difference(results[labels[args.before]], results[labels[args.after]])
    if adding:
        new = verified[-1]
        existing = editions.get(new["evidence_sha256"])
        if args.cut.casefold() in {key.casefold() for key in labels} and existing != args.cut:
            unverified("AMBIGUOUS_CUT", "That cut ID is in use. Restore its evidence or use a distinct ID.")
        prior_keys = {task["task_key"] for result in results[:-1] for task in result["actions"]}
        new_keys = {task["task_key"] for task in results[-1]["actions"]} - prior_keys
        if not existing:
            save(book, original, verified)
        return record(state="DUPLICATE" if existing else "ADDED", cut=existing or args.cut,
                      new_cuts=int(not existing), new_tasks=len(new_keys), approval="NOT_GRANTED")
    first = rows[0]
    return record(state="LISTED", history=SCHEMA, route=first["route"], scope=first["scope"],
                  case_id=first["case_id"], versions=versions, cuts=list(timeline(rows, results)),
                  approval="NOT_GRANTED")


def arguments():
    parser = Parser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", allow_abbrev=False, help="Index a saved receipt and its original packet.")
    show = commands.add_parser("list", allow_abbrev=False, help="Replay all cuts in import order.")
    compare = commands.add_parser("compare", allow_abbrev=False, help="Reopen two named cuts.")
    for command in (add, show, compare):
        command.add_argument("book", help="Private JSON index outside Git.")
        command.add_argument("--tools-dir", default=ROOT.parent)
    add.add_argument("cut")
    add.add_argument("receipt")
    add.add_argument("packet")
    add.add_argument("--reference", help="Original independent terms register.")
    compare.add_argument("before")
    compare.add_argument("after")
    compare.add_argument("--brief", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    args = None
    try:
        args = arguments()
        result = main(args)
    except Problem as error:
        if error.data["reason"] not in ("ARGUMENTS", "OUTPUT_PATH", "PATH", "CUT", "SCOPE", "ROUTE"):
            error.data["state"] = "UNVERIFIED"
        result = record(**error.data)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError, subprocess.SubprocessError):
        result = record(state="UNVERIFIED", reason="HISTORY", next="Check the index, receipts and original inputs.")
    if getattr(args, "brief", False):
        print("\n".join(brief(result)))
    else:
        print(json.dumps(result))
    raise SystemExit(EXITS.get(result["state"], 0))
