"""Exercise the private decision book with four fictional quote reviews."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import connect
import route_history
from agent import absolute, decode, read
from route_compare import compare
from workflows.ops_io import Stop, private


def history(base, expected, *args):
    proc = subprocess.run([sys.executable, "-I", "-B", "-S", "route_history.py", *map(str, args),
                           "--tools-dir", os.path.relpath(base, ROOT)],
                          cwd=ROOT, capture_output=True, timeout=180)
    assert proc.returncode == expected, (args[0], proc.returncode, proc.stdout[:400], proc.stderr)
    if "--brief" in args:
        return proc.stdout.decode()
    result = decode(proc.stdout)
    assert result["authority"] == "none" and result["external_actions"] == 0
    if expected in (2, 4):
        assert result["state"] == ("INVALID" if expected == 2 else "UNVERIFIED")
        assert not {"actions", "changes", "held", "next_owner", "cuts", "steps"} & result.keys()
    else:
        assert result["approval"] == "NOT_GRANTED"
    return result


def write(path, value):
    path.write_text(json.dumps(value, sort_keys=True), encoding="utf-8")


def example(base, work):
    book = work / "history.json"
    original = connect.checkout(base, "deal-desk") / "examples/reviewed-offer.json"
    cuts = []
    for i in range(1, 5):
        cut = f"week-{i}"
        packet, saved, reference = work / cut, work / f"{cut}.json", work / f"register-{i}.json"
        connect.init(base, "terms", packet, strict=True)
        context = packet / "context.json"
        owners = {"approval-graph": "reviewer-2"} if i > 1 else {}
        write(context, dict(decode(read(context)), revision=cut, assignments=owners))
        policy = packet / "deal-desk/policy.json"
        data = decode(read(policy))
        data["policy"]["delay"] = 2
        write(policy, data)
        # Only the third register depends exclusively on a fact left intact by the correction.
        if i == 3:
            register = packet / "approval-graph/register.json"
            data = decode(read(register))
            data["approvals"][0]["facts"] = {"currency": "USD"}
            write(register, data)
        edition = ("terms-3", "terms-3", "terms-4", "terms-5")[i - 1]
        write(reference, dict(decode(read(original)), revision=edition))
        result = connect.review(base, "terms", packet, reference)
        assert result["state"] == ("REVIEW" if i == 3 else "HOLD")
        write(saved, result["receipt"] if i == 3 else result)
        args = ("add", book, cut, saved, packet, "--reference", reference)
        added = history(base, 0, *args)
        assert added["state"] == "ADDED" and added["new_cuts"] == 1
        assert added["new_tasks"] == (2 if i == 1 else 0)
        cuts.append(args)
    report = history(base, 0, "list", book)
    assert [row["cut"] for row in report["cuts"]] == [row[2] for row in cuts]
    assert [row["state"] for row in report["cuts"]] == ["HOLD", "HOLD", "REVIEW", "HOLD"]
    task, = report["cuts"][0]["opened"]
    for i, event in enumerate(("opened", "transferred", "closed", "reopened")):
        assert report["cuts"][i][event] == [task]
    index = decode(read(book))
    assert all(row["versions"] == report["versions"] for row in index["cuts"])
    assert all(row["reference"] == str(args[-1]) for row, args in zip(index["cuts"], cuts))
    print("Four cuts verified. The same approval hold transferred, closed and reopened.", flush=True)
    return book, cuts, task


def checks(base, work):
    book, cuts, task = example(base, work)
    old = read(book)
    for label in ("week-1", "alias"):
        result = history(base, 0, "add", book, label, *cuts[0][3:])
        assert result["state"] == "DUPLICATE" and result["cut"] == "week-1"
        assert result["new_cuts"] == result["new_tasks"] == 0 and read(book) == old
    assert history(base, 4, "add", book, "week-1", *cuts[1][3:])["reason"] == "AMBIGUOUS_CUT"
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (1, 1)):
        left, right = cuts[a], cuts[b]
        result = history(base, 0 if b == 2 else 3, "compare", book, left[2], right[2])
        assert result == compare(base, left[3:5], right[3:5], left[-1], right[-1])
        if a == b:
            assert result["changes"] == []
        else:
            change, = [row for row in result["changes"] if row["tool"] == "approval-graph"]
            assert change["task_key"] == task
            if (a, b) == (0, 1):
                assert change["reassigned"] and not change["evidence_changed"] and len(result["changes"]) == 1
    brief = history(base, 3, "compare", book, "week-3", "week-4", "--brief")
    assert "REVIEW -> HOLD" in brief and task in brief and "NOT_GRANTED" in brief
    assert read(book) == old
    print("Duplicate imports, exact comparison output, brief and arbitrary cut order passed.", flush=True)

    _, _, label, saved, packet, _, reference = cuts[0]
    for path, name in ((saved, saved.name), (reference, reference.name),
                       (packet / "approval-graph/queue.json", "approval-graph/queue.json"),
                       (packet / "context.json", "context.json")):
        data = read(path)
        path.unlink()
        missing = history(base, 4, "compare", book, "week-1", "week-4")
        assert missing["cut"] == label and missing["file"] == name and name in missing["next"]
        path.write_bytes(data + b" ")
        assert history(base, 4, "list", book)["reason"] == "STALE_RECEIPT"
        path.write_bytes(data)
    assert history(work, 4, "list", book)["reason"] == "PIN_DRIFT"
    assert read(book) == old
    for field in ("versions", "reference", "case_id"):
        rows = decode(old)["cuts"]
        rows[0][field] = rows[2]["reference"] if field == "reference" else "edited"
        book.write_bytes(route_history.encode(rows))
        history(base, 4, "list", book)
    book.write_bytes(old + b" ")
    assert history(base, 4, *cuts[0])["reason"] == "BOOK"
    book.write_bytes(old)
    assert history(base, 4, *cuts[0][:-2])["reason"] == "REFERENCE_PATH"
    inside = packet / "local.json"
    inside.write_bytes(read(reference))
    assert history(base, 4, *cuts[0][:-1], inside)["reason"] == "REFERENCE_PATH"
    invalid = work / "invalid.json"
    altered = decode(read(saved))
    altered["actions"].append(altered["actions"][0])
    write(invalid, altered)
    ambiguous = history(base, 4, "add", book, "bad", invalid, packet, "--reference", reference)
    assert ambiguous["reason"] == "AMBIGUOUS_TASKS"
    wrong, other = work / "other", work / "other.json"
    connect.init(base, "terms", wrong, strict=True)
    register = decode(read(reference))
    register["offer"]["quote"] = register["context"]["quote"] = "offer-18"
    write(wrong / "deal-desk/offer.json", register["offer"])
    write(other, register)
    write(invalid, connect.review(base, "terms", wrong, other))
    assert history(base, 2, "add", book, "another", invalid, wrong, "--reference", other)["reason"] == "SCOPE"
    assert read(book) == old
    private_dir = work / "repository"
    (private_dir / ".git").mkdir(parents=True)
    for target in (private_dir / "index.json", packet / "index.json"):
        assert history(base, 2, "add", target, *cuts[0][2:])["reason"] == "OUTPUT_PATH"
        assert not target.exists()
    print("Missing evidence, drift, tampering, ambiguity, mismatched quote and private paths passed.", flush=True)


def independent(base, work):
    packet, receipt, book = work / "quality", work / "quality.json", work / "quality-history.json"
    connect.init(base, "quality", packet)
    write(receipt, connect.review(base, "quality", packet))
    args = ("add", book, "audit", receipt, packet)
    pending = work / "quality-history.json.pending"
    pending.write_bytes(b"another writer")
    assert history(base, 4, *args)["reason"] == "BUSY"
    assert not book.exists() and read(pending) == b"another writer"
    pending.unlink()
    assert history(base, 0, *args)["new_tasks"] == 3
    assert decode(read(book))["cuts"][0]["reference"] is None
    result = history(base, 3, "compare", book, "audit", "audit")
    assert result["relationship"] == "INDEPENDENT" and not result["changes"]
    assert history(base, 2, "compare", book, "audit", "unknown")["reason"] == "CUT"
    print("Independent route, unknown cut and concurrent writer checks passed.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--tools-dir", default=ROOT.parent)
    parser.add_argument("--demo", help="Keep the four fictional cuts in a new private folder.")
    args = parser.parse_args()
    base = absolute(args.tools_dir)
    if args.demo:
        try:
            work = private(route_history.location(args.demo))
            work.mkdir(mode=0o700)
        except (Stop, connect.Problem, OSError):
            parser.error("Choose a new private demo folder outside Git and installed tools.")
        example(base, work)
    else:
        with TemporaryDirectory() as folder:
            work = private(Path(folder))
            independent(base, work)
            checks(base, work)
