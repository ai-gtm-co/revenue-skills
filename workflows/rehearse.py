"""Rehearse conditional writes, duplicate deliveries, restart and rollback entirely in memory."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from operations import MIGRATE, example, fingerprint, read_batch, review, rt


def change_set(batch, report):
    rt.require(report["gates"]["stage"]["state"] == "REVIEW", "STAGING_BLOCKED")
    images = {r["values"]["target"]: r["values"]["plan"]
              for r in report["checks"][MIGRATE]["records"] if r["values"]["action"] != "KEEP"}
    steps = []
    for msg in sorted(batch["tables"]["outbox"], key=lambda r: r["offset"]):
        rt.require(msg["entity"] in images, "UNKNOWN_PLAN")
        image = images[msg["entity"]]
        steps.append(dict(offset=msg["offset"], key=msg["key"], entity=msg["entity"],
                          digest=fingerprint(image), image=image))
    return steps


def apply(state, event):
    """A receipt exists for a logical effect. A cursor belongs to a physical position."""
    step, key, target = event["offset"], event["key"], event["entity"]
    plan = event["image"]
    rt.require(event["digest"] == fingerprint(plan) and plan["proposed"]["id"] == target, "BODY")
    prior = state["receipts"].get(key)
    if prior:
        rt.require(prior["digest"] == event["digest"] and prior["entity"] == target, "KEY_CONFLICT")
        rt.require(state["rows"].get(target) == plan["proposed"], "REPLAY_DRIFT")
    else:
        rt.require(step == state["cursor"] + 1, "GAP")
        rt.require(state["rows"].get(target) == plan["expect"], "STALE_BEFORE_IMAGE")
        state["rows"][target] = deepcopy(plan["proposed"])
        state["receipts"][key] = dict(digest=event["digest"], entity=target, offset=step)
    if step == state["cursor"] + 1:
        state["cursor"] = step
    rt.require(step <= state["cursor"], "NONCONTIGUOUS")
    return "SKIP_RECEIPT" if prior else "STAGED"


def undo(rows, steps):
    # Preflight the full inverse in a private copy so a late conflict never creates a partial restore.
    candidate = deepcopy(rows)
    seen = set()
    for item in reversed(steps):
        if item["key"] in seen:
            continue
        seen.add(item["key"])
        back = item["image"]["undo"]
        target = item["entity"]
        if candidate.get(target) != back["expect"]:
            return None, target
        if back["restore"] is None:
            del candidate[target]
        else:
            candidate[target] = deepcopy(back["restore"])
    return candidate, None


def simulate(batch, stop, changed=None):
    report = review(batch)
    if report["gates"]["stage"]["state"] != "REVIEW":
        return dict(state="HOLD", stage=report["gates"]["stage"], binding=report["binding"],
                    simulated_writes=0, authority="none")
    steps = change_set(batch, report)
    rt.require(0 <= stop <= len(steps), "INTERRUPTION")
    initial = rt.index(batch["tables"]["targets"])
    cursor = batch["parameters"]["event-delivery"]["checkpoint"]
    state = dict(rows=deepcopy(initial), cursor=cursor, receipts={})
    for cmd in steps[:stop]:
        apply(state, cmd)
    # Serialize the modeled checkpoint. Resume by replaying the entire window, including the prefix.
    checkpoint = json.dumps(state, sort_keys=True)
    resumed = json.loads(checkpoint)
    actions = [apply(resumed, cmd) for cmd in steps]
    expected = dict(initial, **rt.index(batch["tables"]["planned"]))
    rt.require(expected == resumed["rows"], "FINAL_IMAGE")
    if changed is not None:
        rt.require(changed in {s["entity"] for s in steps}, "UNTOUCHED_DESTINATION")
        resumed["rows"][changed]["version"] += 1
    restored, conflict = undo(resumed["rows"], steps)
    rt.require(conflict or restored == initial, "RESTORE")
    return dict(schema="cutover-rehearsal/1", authority="none", external_actions=0,
                state="HOLD" if conflict or report["gates"]["cutover"]["state"] == "HOLD" else "REVIEW",
                source_cutover=report["gates"]["cutover"], checkpoint=state["cursor"],
                final_offset=resumed["cursor"], logical_effects=len(resumed["receipts"]),
                resumed_effects=actions.count("STAGED"), skipped=actions.count("SKIP_RECEIPT"),
                matched_before_intervention=True, conflict=conflict, restored=restored == initial,
                applied_inverses=0 if conflict else len(resumed["receipts"]),
                next="Get a fresh image for the changed destination." if conflict else
                     "Keep the independent destination readback and source decision separate from this simulation.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    source = cli.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--read", type=Path)
    cli.add_argument("--register", type=Path)
    cli.add_argument("--repaired", action="store_true")
    cli.add_argument("--interrupt", type=int, default=0, help="Stop after N physical offsets and reload")
    cli.add_argument("--drift", help="Increase a staged destination version before rolling back")
    args = cli.parse_args()
    if bool(args.register) != bool(args.read) or args.read and args.repaired:
        cli.error("Pair --read with --register or choose a fictional example")
    try:
        data = example(args.repaired) if args.demo else read_batch(args.read, args.register)
        print(json.dumps(simulate(data, args.interrupt, args.drift), indent=2))
    except (KeyError, OSError, ValueError, TypeError, OverflowError, RecursionError):
        cli.error("Check population, controlled inputs, interruption point and destination")
