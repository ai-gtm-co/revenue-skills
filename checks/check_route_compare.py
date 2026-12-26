"""Compare freshly saved fictional routes against their original local packets."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import connect
import replay
from agent import EXITS, Problem, absolute, decode, read, snapshot, suggest
from route_compare import compare
from route_evidence import digest


def command(base, expected, *args):
    result = subprocess.run([sys.executable, "-I", "-B", "-S", "connect.py", *map(str, args),
                             "--tools-dir", str(base)], cwd=ROOT, capture_output=True, timeout=120)
    assert result.returncode == expected, (args[0], result.returncode, result.stdout[:450], result.stderr)
    return result.stdout.decode() if "--brief" in args else decode(result.stdout)


def write(path, data):
    path.write_text(json.dumps(data, sort_keys=True), encoding="utf-8")


def options(before, after, reference=None):
    args = ["compare", "--before", *before, "--after", *after]
    if reference:
        args.extend(["--before-reference", reference, "--after-reference", reference])
    return args


def withheld(base, args, reason, code=4):
    result = command(base, code, *args)
    assert result["state"] == ("UNVERIFIED" if code == 4 else "INVALID") and result["reason"] == reason, result
    assert result["authority"] == "none" and result["external_actions"] == 0
    assert set(result) <= {"schema", "tool", "state", "authority", "external_actions",
                           "reason", "next", "tool_required"}


def terms(base, tmp):
    reference = connect.checkout(base, "deal-desk") / "examples/reviewed-offer.json"
    reviews = []
    for stage, delay in (("before", 3), ("after", 2)):
        folder, saved = tmp / stage, tmp / (stage + ".json")
        command(base, 0, "init", "terms", folder, "--strict")
        policy = folder / "deal-desk/policy.json"
        data = decode(read(policy))
        data["policy"]["delay"] = delay
        write(policy, data)
        result = command(base, 3, "run", "terms", folder, "--reference", reference, "--save", saved)
        assert decode(read(saved)) == result and result["receipt"]["schema"] == "review-route/2"
        reviews.append((saved, folder))

    before, after = reviews
    args = options(before, after, reference)
    original = {p: read(p) for p in tmp.rglob("*") if p.is_file()}
    result = command(os.path.relpath(base, ROOT), 3, *args)
    assert result["before"] == result["after"] == result["state"] == "HOLD"
    assert result["approval"] == "NOT_GRANTED" and result["authority"] == "none" and result["external_actions"] == 0
    assert result["changed_inputs"] == ["deal-desk/policy.json"]
    change, = result["changes"]
    assert change["tool"] == "deal-desk" and change["evidence_changed"] and not change["reassigned"]
    assert change["before"]["state"] == "HOLD" and change["after"]["state"] == "REVIEW"
    assert [change[s]["requested_wait_minutes"] for s in ("before", "after")] == [3, 2]
    assert change["state_changed"] and change["blockers_changed"]
    assert change["before"]["blockers"] and not change["after"]["blockers"]
    held, = result["held"]
    assert held["tool"] == "approval-graph" and held["owner"] == result["next_owner"] == "Approval register owner"
    assert held["next"] == result["next"]
    brief = command(base, 3, *args, "--brief")
    for value in ("terms  HOLD -> HOLD", "deal-desk  HOLD -> REVIEW", "3 -> 2 minutes", "Held  approval-graph",
                  "NOT_GRANTED", change["task_key"], *change["before"]["blockers"]["codes"], held["owner"], result["next"],
                  *result["changed_inputs"], "No external actions"):
        assert value in brief, (value, brief)
    assert original == {p: read(p) for p in tmp.rglob("*") if p.is_file()}
    # Both terms companions also live directly under the same owner in a grouped installation.
    flat = connect.checkout(base, "deal-desk").parent
    if flat != base:
        assert command(flat, 3, *args) == result
    unchanged = command(base, 3, *options(after, after, reference))
    assert unchanged["changes"] == unchanged["changed_inputs"] == [] and not unchanged["evidence_changed"]
    assert unchanged["held"] == [held]

    # The saved envelope and bare receipt may each order their keyed lists differently.
    reordered = decode(read(before[0]))
    reordered["steps"].reverse()
    reordered["receipt"]["steps"].reverse()
    write(tmp / "reordered.json", reordered)
    bare = decode(read(after[0]))["receipt"]
    bare["steps"].reverse()
    write(tmp / "bare.json", bare)
    pairs = (tmp / "reordered.json", before[1]), (tmp / "bare.json", after[1])
    assert command(base, 3, *options(*pairs, reference)) == result
    return before, after, reference


def reassignment(base, tmp, before, after, reference):
    folder = tmp / "transferred"
    connect.init(base, "terms", folder, strict=True)
    (folder / "deal-desk/policy.json").write_bytes(read(after[1] / "deal-desk/policy.json"))
    context = decode(read(folder / "context.json"))
    context.update(revision="review-2", assignments={"approval-graph": "reviewer-2"})
    write(folder / "context.json", context)
    transferred = tmp / "transferred.json", folder
    command(base, 3, "run", "terms", folder, "--reference", reference, "--save", transferred[0])
    args = options(after, transferred, reference)
    result = command(base, 3, *args)
    row, = result["changes"]
    original = next(t for t in decode(read(after[0]))["actions"] if t["tool"] == "approval-graph")
    assert result["evidence_changed"] and result["changed_inputs"] == ["context.json"]
    assert row["task_key"] == original["task_key"] == result["next_task_key"]
    assert row["reassigned"] and not (row["state_changed"] or row["evidence_changed"] or row["blockers_changed"])
    assert row["before"]["owner"] == original["owner"] and row["after"]["owner"] == result["next_owner"] == "reviewer-2"
    brief = command(base, 3, *args, "--brief")
    assert "Approval register owner -> reviewer-2" in brief and "Next  reviewer-2" in brief
    assert "Route evidence changed" in brief and "step evidence unchanged" in brief
    # One reviewer can hold both tasks while the timing evidence changes.
    context["assignments"] = {"approval-graph": "reviewer-2", "deal-desk": "reviewer-2"}
    write(folder / "context.json", context)
    shared = tmp / "shared.json", folder
    command(base, 3, "run", "terms", folder, "--reference", reference, "--save", shared[0])
    both = command(base, 3, *options(before, shared, reference))
    assert {r["task_key"] for r in both["changes"] if r["reassigned"]} == {
        r["task_key"] for r in decode(read(before[0]))["actions"]}
    assert [r["tool"] for r in both["changes"] if r["evidence_changed"]] == ["deal-desk"]
    withheld(base, args, "STALE_RECEIPT")


def tampering(base, tmp, before, after, reference):
    path = tmp / "edited.json"
    args = options((path, before[1]), after, reference)
    for fields, value in (
        (("schema",), "decision-replay/1"), (("receipt", "schema"), "review-route/1"),
        (("receipt", "steps", 0, "task_key"), None),
        (("actions", 0, "task_key"), decode(read(before[0]))["actions"][1]["task_key"]),
        (("receipt", "steps", 0, "task_key"), "task-000000000000000000000000"),
        (("actions", 0, "owner"), "reviewer-3"), (("steps", 0, "facts", "requested_wait_minutes"), 2),
        (("steps", 1, "decision", "state"), "REVIEW"), (("state",), "REVIEW"), (("external_actions",), False),
        (("receipt", "context", "revision"), "review-3"), (("receipt", "approval"), "GRANTED"),
        (("receipt", "steps", 0, "revision"), "0" * 40), (("receipt", "steps", 0, "contract"), "combined/9"),
        (("receipt", "relationship", "shared", "reference"), "deal-other"),
    ):
        document = decode(read(before[0]))
        obj = document
        for field in fields[:-1]:
            obj = obj[field]
        obj[fields[-1]] = value
        write(path, document)
        if fields[-1] == "schema":
            withheld(base, args, "RECEIPT", 2)
        elif fields[-1] == "task_key" and (not value or fields[0] == "actions"):
            withheld(base, args, "AMBIGUOUS_TASKS")
        else:
            withheld(base, args, "RECEIPT_MISMATCH")
    # Even consistent copies and a recomputed decision hash cannot establish what the tool returned.
    forged = decode(read(before[0]))
    forged["steps"][0]["owner"] = "unverified-reviewer"
    for task in (forged["receipt"]["steps"][0], forged["actions"][0]):
        task.update(owner="unverified-reviewer", receipt_sha256=digest(forged["steps"][0]))
    write(path, forged)
    withheld(base, args, "RECEIPT_MISMATCH")
    brief = command(base, 4, *args, "--brief")
    assert "UNVERIFIED" in brief and "RECEIPT_MISMATCH" in brief and "task-" not in brief and "reviewer" not in brief
    path.write_bytes(b'{"schema":"review-route/2","schema":"review-route/2"}')
    withheld(base, args, "PACKET", 2)
    write(path, replay.replay("terms", "before", base))
    withheld(base, args, "RECEIPT", 2)
    duplicate = decode(read(before[0]))["receipt"]
    duplicate["steps"].append(duplicate["steps"][0])
    write(path, duplicate)
    withheld(base, args, "AMBIGUOUS_TASKS")
    withheld(base, options(before, (after[0], before[1]), reference), "STALE_RECEIPT")
    withheld(base, options(before, after), "REFERENCE_PATH")
    withheld(base, options(before, after, reference) + ["--save", tmp / "unexpected.json"], "ARGUMENTS", 2)
    assert not (tmp / "unexpected.json").exists()
    withheld(tmp, options(before, after, reference), "PIN_DRIFT")


def during_comparison(base, before, after, reference):
    review = connect.review
    path = before[1] / "context.json"
    original = read(path)

    def change_first(*args):
        current = review(*args)
        if args[2] == after[1]:
            path.write_bytes(original + b" ")
        return current

    with patch.object(connect, "review", side_effect=change_first):
        try:
            compare(base, before, after, reference, reference)
        except Problem as error:
            assert error.data["reason"] == "INPUT_CHANGED" and error.data["state"] == "UNVERIFIED"
        else:
            raise AssertionError("Changed packet accepted")
        finally:
            path.write_bytes(original)


def distinct_references(base, tmp, after, reference):
    folder, other = tmp / "another", tmp / "register.json"
    connect.init(base, "terms", folder, strict=True)
    (folder / "deal-desk/policy.json").write_bytes(read(after[1] / "deal-desk/policy.json"))
    # A different fictional register depends on the currency, which the correction left alone.
    path = folder / "approval-graph/register.json"
    register = decode(read(path))
    register["approvals"][0]["facts"] = {"currency": "USD"}
    write(path, register)
    offer = decode(read(reference))
    offer["revision"] = "terms-4"
    write(other, offer)
    second = tmp / "another.json", folder
    command(base, 0, "run", "terms", folder, "--reference", other, "--save", second[0])
    args = options(after, second) + ["--before-reference", reference, "--after-reference", other]
    result = command(base, 0, *args)
    assert result["before"] == "HOLD" and result["state"] == result["after"] == "REVIEW"
    assert result["changed_inputs"] == ["@reference", "approval-graph/register.json"]
    assert not result["held"] and result["approval"] == "NOT_GRANTED" and result["next_owner"] == "Commercial owner"
    withheld(base, options(after, second, reference), "STALE_RECEIPT")
    # Both sides validate individually, but the same case cannot stand in for another quote.
    offer["offer"]["quote"] = offer["context"]["quote"] = "offer-18"
    write(other, offer)
    write(folder / "deal-desk/offer.json", offer["offer"])
    different = tmp / "other-quote.json", folder
    command(base, 0, "run", "terms", folder, "--reference", other, "--save", different[0])
    withheld(base, options(after, different) + ["--before-reference", reference, "--after-reference", other],
             "SCOPE", 2)


def route_pair(base, tmp, route):
    pair = []
    for stage in ("before", "after"):
        work = tmp / (route + "-" + stage)
        work.mkdir()
        # Reuse the paired examples' exact packet edits. Only the full run result goes into compare.
        state, *_ = replay.route_case(route, stage == "after", work, base)
        saved, folder = work / "result.json", work / "packet"
        command(base, EXITS[state], "run", route, folder, "--save", saved)
        pair.append((saved, folder))
    return pair


def mapping_change(base, tmp, original):
    # Keep an independent copy of the original inputs while adding a reviewed column map.
    folder = tmp / "mapped"
    connect.init(base, "quality", folder)
    spec = decode(read(ROOT / "workflow.json"))
    mapping = suggest(snapshot(folder / "revenue-skills", spec), "revenue-skills")
    assert not mapping["issues"]
    mapping["approved"] = True
    profile = folder / "revenue-skills.columns.json"
    write(profile, mapping)
    mapped = tmp / "mapped.json", folder
    command(base, 3, "run", "quality", folder, "--save", mapped[0])
    args = options(original, mapped)
    result = command(base, 3, *args)
    change, = result["changes"]
    assert result["changed_inputs"] == [profile.name] and change["tool"] == "revenue-skills"
    assert change["evidence_changed"] and not (change["state_changed"] or change["blockers_changed"])
    profile.write_bytes(read(profile) + b" ")
    withheld(base, args, "STALE_RECEIPT")


def source_scope(base, tmp, original):
    folder = tmp / "different-population"
    connect.init(base, "quality", folder)
    # The source and its columns agree, but the route label alone cannot identify this population.
    for name in ("revenue-skills/scope.json", "revenue-skills/tables/columns.json"):
        path = folder / name
        write(path, dict(decode(read(path)), scope="south"))
    second = tmp / "south.json", folder
    command(base, 3, "run", "quality", folder, "--save", second[0])
    withheld(base, options(original, second), "SCOPE", 2)


def legacy(base, tmp, route, reference=None):
    folder = tmp / ("legacy-" + route)
    connect.init(base, route, folder, strict=route == "terms")
    tools = connect.LEGACY[route]
    module = tools[1]
    connect.call(base, module, None, "init", folder / module)
    write(folder / "controls.json", {tool: connect.defaults(tool, None) for tool in tools})
    old = tmp / (folder.name + ".json"), folder
    flags = ["--reference", reference] if reference else []
    result = command(base, 4, "run", route, folder, "--save", old[0], *flags)
    assert result["legacy_independent"] and len(result["steps"]) == 3
    withheld(base, options(old, old, reference), "RELATIONSHIP_UNVERIFIED")


def other_routes(base, tmp, terms_after):
    for route in ("inbound", "quality", "pipeline", "outbound", "correction"):
        before, after = route_pair(base, tmp, route)
        if route in ("pipeline", "outbound", "correction"):
            reason = "RELATIONSHIP_UNVERIFIED" if route == "correction" else "INCOMPLETE_ROUTE"
            withheld(base, options(before, after), reason)
            args = options(after, after)
            result = command(base, 3, *args)
            assert not result["changes"]
        else:
            args = options(before, after)
            result = command(base, 3, *args)
            change, = result["changes"]
            assert change["evidence_changed"] and not change["state_changed"] and change["blockers_changed"]
            count = "linked_cases_waiting" if route == "inbound" else "duplicate_groups"
            assert change["before"]["blockers"]["counts"][count] == 1
            assert change["after"]["blockers"]["counts"][count] == 0
        expected = "SHARED_CONTEXT" if route in ("correction", "inbound") else "INDEPENDENT"
        assert result["relationship"] == expected and result["held"] and result["state"] == "HOLD"
        assert result["authority"] == "none" and result["external_actions"] == 0
        brief = command(base, 3, *args, "--brief")
        assert f"{route}  {result['before']} -> {result['after']}  |  {expected}" in brief
        assert f"Next  {result['next_owner']}  |  {result['next']}" in brief
        assert "NOT_GRANTED" in brief and "No external actions" in brief
        assert ("No task changes." in brief) == (not result["changes"])
        for held in result["held"]:
            assert f"Held  {held['tool']}  |  {held['owner']}" in brief and held["task_key"] in brief
        for row in result["changes"]:
            assert row["task_key"] in brief
            for key, value in row["after"]["blockers"]["counts"].items():
                assert f"{key}={value}" in brief
        if route == "quality":
            withheld(base, options(terms_after, after), "ROUTE", 2)
            mapping_change(base, tmp, before)
            source_scope(base, tmp, before)
            path = before[1] / "context.json"
            context = decode(read(path))
            for key in ("case_id", "scope"):
                write(path, dict(context, **{key: "another"}))
                changed = tmp / (key + ".json"), before[1]
                command(base, 3, "run", route, before[1], "--save", changed[0])
                withheld(base, options(changed, after), "SCOPE", 2)
        if route == "correction":
            # A declared case can be internally inconsistent even in two identical, reproducible receipts.
            path = after[1] / "context.json"
            write(path, dict(decode(read(path)), case_id="deal-other"))
            changed = tmp / "wrong-case.json", after[1]
            command(base, 3, "run", route, after[1], "--save", changed[0])
            withheld(base, options(changed, changed), "CASE_LINK")
        print(route, "comparison checks passed.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--tools-dir", default=ROOT.parent)
    base = absolute(parser.parse_args().tools_dir)
    with TemporaryDirectory() as work:
        tmp = Path(work)
        before, after, reference = terms(base, tmp)
        print("Saved terms, JSON and brief, idempotence and stable task order passed.", flush=True)
        reassignment(base, tmp, before, after, reference)
        tampering(base, tmp, before, after, reference)
        during_comparison(base, before, after, reference)
        distinct_references(base, tmp, after, reference)
        print("Reassignment, conflicting receipts, stale inputs and comparison drift passed.", flush=True)
        legacy(base, tmp, "terms", reference)
        legacy(base, tmp, "inbound")
        print("Unverified legacy relationships withheld.", flush=True)
        other_routes(base, tmp, after)
