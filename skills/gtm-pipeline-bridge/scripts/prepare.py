"""Turn two native opportunity exports into a controlled, replayable weekly input."""
import argparse
import csv
from datetime import datetime
from hashlib import sha256
import json
import re
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from mapped import TEMPLATES, mapped, mapping, template
from run import bridge
from skillio import Input, day, fields, load, money, need, unique


class Hold(Input):
    pass


def control(condition, remedy):
    if not condition:
        raise Hold(remedy)


def tick(x):
    need(type(x) is str and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", x),
         "Use UTC timestamps to the second")
    return datetime.strptime(x, "%Y-%m-%dT%H:%M:%SZ")


def weekly_id(value, field):
    need(type(value) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", value),
         f"Check {field}. Use up to 80 letters, digits, dots, underscores or hyphens, starting with a letter or digit.")
    return value


def package(source, controls, spec, destination):
    need(not destination.exists() and not destination.is_symlink(), "Choose a fresh output directory")
    policy = load(source / "policy.json")
    control_file = load(controls)
    rules = mapping(load(spec))
    fields(policy, "schema scope edition follows restates reason previous current start end "
                   "owner due source revision stages old new synthetic")
    fields(control_file, "schema scope edition steward previous current events decisions")
    need(policy["schema"] == "weekly-cut/2" and control_file["schema"] == "close-control/1"
         and type(policy["synthetic"]) is bool and day(policy["start"]) <= day(policy["end"])
         and tick(policy["previous"]) < tick(policy["current"]) <= tick(policy["due"]), "Check window and clock")
    for f in ("edition", "scope", "owner", "source", "revision"):
        weekly_id(policy[f], "policy." + f)
    for f in ("follows", "restates", "reason"):
        if policy[f] is not None:
            weekly_id(policy[f], "policy." + f)
    need(bool(policy["restates"]) == bool(policy["reason"]), "Supply a reason for every restatement")
    need(type(control_file["events"]) is list and type(control_file["decisions"]) is list,
         "Use event and decision lists")
    control(weekly_id(control_file["steward"], "control.steward") not in (policy["source"], policy["owner"])
            and all(control_file[k] == policy[k] for k in ("scope", "edition")),
            "Use an independently owned roster for this scope and edition.")
    for category in ("stages", "old", "new"):
        need(isinstance(policy[category], list), "Use a list for " + category)
        for value in policy[category]:
            weekly_id(value, "policy." + category)
    stages = set(unique(policy["stages"]))
    need(all(set(unique(policy[k])) <= stages and policy[k] and
             not set(policy[k]).intersection({"won", "lost"}) for k in ("old", "new")), "Check stage rules")
    exports = {}
    for side in ("previous", "current"):
        try:
            rows = mapped(source / (side + ".csv"), rules)
        except Input as exc:
            raise Input(f"{side} export. {exc}") from None
        need(all(r["stage"] in stages for r in rows.values()), "Add the mapped stages to the policy")
        meta = control_file[side]
        fields(meta, "at ids complete pages_expected pages_received")
        control(meta["complete"] is True and meta["at"] == policy[side]
                and type(meta["pages_expected"]) is type(meta["pages_received"]) is int
                and 0 < meta["pages_expected"] == meta["pages_received"]
                and type(meta["ids"]) is list and len(meta["ids"]) == len(rows)
                and set(meta["ids"]) == set(rows), f"Reconcile {side} pages, cutoff and roster.")
        exports[side] = rows

    observed = set()
    for event in control_file["events"]:
        fields(event, "deal kind effective proof")
        for field in ("deal", "proof"):
            weekly_id(event[field], "event." + field)
        k = event["deal"]
        prior, present = k in exports["previous"], k in exports["current"]
        control(prior != present and k not in observed and event["kind"] in (
            ("exited", "scope_out") if prior else ("created", "scope_in")) and
            tick(policy["previous"]) < tick(event["effective"]) <= tick(policy["current"]),
            "Check membership proof, event direction and effective time.")
        observed.add(k)
    for decision in control_file["decisions"]:
        fields(decision, "issue action reviewer owner proof")
        for field, v in decision.items():
            weekly_id(v, "decision." + field)
        need(decision["action"] in ("transfer", "decline", "resolve"), "Check decision action")

    def canonical(side):
        return {k: dict(row, amount=money(row["amount"]), close=day(row["close"]))
                for k, row in exports[side].items()}

    result = bridge(canonical("previous"), canonical("current"),
                    {k: policy[k] for k in ("start", "end")})
    queue = [dict(change, owner=policy["owner"], due=policy["due"]) for change in result["changes"]
             if change["reason"] in ("appeared", "disappeared")]
    # Membership changes outside the reporting window also need a named human.
    tagged = {q["id"] for q in queue}
    for k in sorted((exports["previous"].keys() ^ exports["current"].keys()) - tagged):
        row = exports["previous"].get(k) or exports["current"][k]
        queue.append(dict(id=k, currency=row["currency"], change=0, owner=policy["owner"],
                          due=policy["due"], reason="disappeared" if k in exports["previous"] else "appeared"))
    normalized = {side: {k: [r["stage"], money(r["amount"]), r["currency"], r["close"]]
                         for k, r in rows.items()} for side, rows in exports.items()}
    bound = dict(policy=policy, control=control_file, **normalized)
    digest = sha256(json.dumps(bound, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    report = dict(schema="bridge-handoff/1", unit="hundredths", state="HOLD" if queue else "REVIEW",
                  normalized_digest=digest,
                  synthetic=policy["synthetic"], scope=policy["scope"], edition=policy["edition"],
                  map_revision=rules["revision"], map_digest=sha256(json.dumps(rules, sort_keys=True).encode()).hexdigest(),
                  basis="all open stages in the close window", bridge=result["bridge"],
                  queue=queue, owner=policy["owner"], authority="none", external_actions=0,
                  next="Review membership evidence and the separate stage definitions at weekly close.")
    with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
        stage = Path(folder) / "cut"
        stage.mkdir()
        for side, data in exports.items():
            with (stage / (side + ".csv")).open("x", encoding="utf8", newline="") as f:
                export = csv.writer(f, lineterminator="\n")
                export.writerow("deal_id stage amount_minor currency close_date".split())
                for k, row in sorted(data.items()):
                    export.writerow([k, row["stage"], money(row["amount"]), row["currency"], row["close"]])
        for name, doc in (("control", control_file), ("policy", policy), ("handoff", report)):
            (stage / (name + ".json")).write_text(json.dumps(doc, indent=2) + "\n", encoding="utf8")
        need(not destination.exists(), "Choose a new directory")
        stage.rename(destination)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--source", type=Path)
    mode.add_argument("--template", choices=TEMPLATES)
    mode.add_argument("--demo", action="store_true")
    p.add_argument("--control", type=Path)
    p.add_argument("--map", type=Path)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    if args.demo and (args.map or args.control or args.out):
        p.error("Run --demo alone. For private files use --source with --control, --map and --out.")
    if args.template and (args.map or args.control):
        p.error("Use --template with an unused --out path only.")
    try:
        if args.template:
            need(args.out is not None and not args.out.exists(), "Choose a fresh JSON filename.")
            with args.out.open("x", encoding="utf8") as stream:
                stream.write(json.dumps(template(args.template), indent=2) + "\n")
            result = dict(state="DRAFT", confirmed=False)
        elif args.demo:
            demo = HERE.parent / "examples/weekly"
            with tempfile.TemporaryDirectory() as tmp:
                result = package(demo / "exports", demo / "steward.json", demo / "map.json", Path(tmp) / "cut")
        else:
            need(args.control and args.map and args.out, "Supply --map, --control and --out")
            result = package(args.source, args.control, args.map, args.out)
        print(json.dumps(result, indent=2))
        return 3 if result["state"] == "HOLD" else 0
    except Hold as exc:
        print(json.dumps(dict(state="UNVERIFIED", error=str(exc), output_created=False)))
        return 4
    except OSError:
        print(json.dumps(dict(state="UNAVAILABLE", error="Check the input and destination paths.")))
        return 5
    except (ValueError, TypeError, KeyError, RecursionError, OverflowError, csv.Error) as exc:
        print(json.dumps(dict(state="INVALID", error=str(exc) if isinstance(exc, Input) else "Check the export contract.")))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
