"""Run a typed revenue check with explicit process states and a local operator handoff."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from local_paths import local_path
import exports
from operator_memo import memo, normalize
from library import INVENTORY, ROOT, checked, evaluate, plain, rt
from operator_detail import DETAILS, recheck

EXITS = {"REVIEW": 0, "INVALID": 2, "HOLD": 3, "UNVERIFIED": 4, "UNAVAILABLE": 5}
CONTROL_CODES = {"POPULATION_MISMATCH", "INDEPENDENT_CONTROL", "CONTROL_EXPIRED", "CONTROL_SCOPE"}


def fingerprint(obj):
    return sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def versioned(slug, packet, absent):
    value = normalize(packet) if slug == "gtm-routing-simulation" else packet
    value = deepcopy(value)
    if absent:
        rt.require(slug == "gtm-routing-simulation", "ABSENCE_SCOPE")
        for name in ("baseline", "proposal"):
            people = rt.index(value["tables"][name])
            for member in absent:
                rt.require(member in people, "UNKNOWN_REP")
                people[member]["reserved"] = people[member]["slots"]
    result = evaluate(slug, value)
    state = result["state"] if result["population"] == "CHECKED" else "UNVERIFIED"
    detail = DETAILS.get(slug[4:])
    work = detail(value, result) if detail and state != "UNVERIFIED" else {}
    return dict(schema="operating-review/1", skill=slug, owner=result["owner"], state=state,
                _keys=[r["id"] for r in result.get("records", [])],
                next=result["next"], input_digest=fingerprint(value), date=value["as_of"],
                currency=value["currency"], scope=value["scope"], external_actions=0, authority="none",
                population=result["population"], issues=result["issues"], metrics=result["metrics"],
                records_due=[{"id": r["id"], "reasons": r["issues"]}
                             for r in result.get("records", []) if r["issues"]], work=work)


def compare(slug, now, packet, earlier):
    rt.require(all(r["scope"] == now["scope"] and r["currency"] == now["currency"]
                   and r["date"] <= now["date"] for r in earlier), "DIFFERENT_SCOPE_OR_CUT")
    rt.require(all(r["population"] == "CHECKED" for r in earlier), "INDEPENDENT_CONTROL")
    before = earlier[-1]
    a = {r["id"] for r in before["records_due"]}
    b = {r["id"] for r in now["records_due"]}
    comparison = dict(previous_digest=before["input_digest"], prior_issues=sorted(a),
                      new_issues=sorted(b-a), still_held=sorted(a & b),
                      no_longer_flagged=sorted((a-b).intersection(now["_keys"])),
                      absent_from_new_review=sorted(a-set(now["_keys"])))
    if slug == "gtm-crm-migration":
        review = recheck(before["work"], packet)
        # Old proposals cannot survive if the new source or policy has changed.
        changes = {c["source"]: c for c in now["work"]["proposed"]}
        old = {c["source"]: c for c in before["work"]["proposed"]}
        for row in review:
            if row["state"] == "STILL_PROPOSED" and changes.get(row["source"]) != old[row["source"]]:
                row["state"] = "SOURCE_OR_POLICY_CHANGED"
        held = {r["source"] for r in review if r["state"] in ("CONCURRENT_EDIT", "SOURCE_OR_POLICY_CHANGED")}
        if held:
            now["state"] = "HOLD"
            now["next"] = "Resolve changed targets and obtain a fresh review of the remaining plan."
            now["work"]["proposed"] = [v for v in changes.values() if v["source"] not in held]
        comparison["old_plan_readback"] = review
    if slug == "gtm-routing-simulation":
        history = sorted([*earlier, now], key=lambda r: r["date"])
        rt.require(len({r["date"] for r in history}) == len(history), "REPEATED_SERVICE_DATE")
        by_area = defaultdict(Counter)
        for cut in history:
            for area, team in cut["work"]["by_area"].items():
                by_area[area].update(team)
        comparison["service_days"] = len(history)
        comparison["matched_capacity"] = all(r["work"]["equal_slot_budget"] for r in history)
        comparison["by_area"] = {k: dict(v) for k, v in by_area.items()}
        comparison["displaced_total"] = sum(len(c["work"]["displaced"]) for c in history)
    if slug == "gtm-data-quality":
        comparison["held_delta_minor"] = now["metrics"]["at_risk_minor"] - before["metrics"]["at_risk_minor"]
    if slug == "gtm-conversion-revisions":
        comparison["previous_publication"] = before["work"]["entries"]
    now["comparison"] = comparison


def operate(args):
    slug = "gtm-" + args.skill.removeprefix("gtm-")
    rt.require(slug in exports.TYPED, "CHOOSE_TYPED_SKILL")
    if args.demo:
        path = ROOT / "skills" / slug / "examples" / ("repaired.json" if args.repaired else "input.json")
        checked(path, INVENTORY["units"][slug]["files"])
        packet = rt.load(path)
    elif args.tables:
        packet = exports.assemble(slug, args.tables, args.register)
    else:
        packet = rt.load(plain(args.input))
    now = versioned(slug, packet, args.absent)
    now["synthetic"] = True if args.demo else None
    now["absence_scenario"] = sorted(args.absent)
    if args.prior and now["state"] != "UNVERIFIED":
        prior = [versioned(slug, rt.load(plain(path)), args.absent) for path in args.prior]
        compare(slug, now, packet, prior)
    now.pop("_keys")
    if args.out:
        exports.write(args.out, now)
    return now


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("skill", help="Typed skill name, with or without gtm-")
    modes = p.add_mutually_exclusive_group(required=True)
    modes.add_argument("--demo", action="store_true")
    modes.add_argument("--input", type=local_path)
    modes.add_argument("--tables", type=local_path)
    p.add_argument("--repaired", action="store_true")
    p.add_argument("--memo", action="store_true", help="Print an operator brief. --out retains all details.")
    p.add_argument("--register", type=local_path)
    p.add_argument("--absent", action="append", default=[], help="Reserve all of this rep's slots in both plans")
    p.add_argument("--prior", type=local_path, action="append", help="Earlier controlled input. Repeat for service days.")
    p.add_argument("--out", type=local_path, help="New private handoff file")
    args = p.parse_args()
    if (args.repaired and not args.demo) or bool(args.tables) != bool(args.register):
        p.error("Pair --tables with --register. Use --repaired with --demo.")
    if len(args.prior or []) > 52:
        p.error("Select at most 52 prior service days.")
    if len(args.prior or []) > 1 and args.skill.removeprefix("gtm-") != "routing-simulation":
        p.error("Multiple prior service days apply to routing only.")
    try:
        answer = operate(args)
    except FileExistsError:
        answer = dict(state="INVALID", error="CHOOSE_NEW_OUTPUT")
    except OSError:
        answer = dict(state="UNAVAILABLE", error="CHECK_INPUT_OR_STORAGE")
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError) as exc:
        issue = str(exc) if type(exc) in (ValueError, rt.Hold) and re.fullmatch("[A-Z_]{3,64}", str(exc)) else "CHECK_CONTRACT"
        answer = dict(state="UNVERIFIED" if issue in CONTROL_CODES else "INVALID", error=issue)
    print(memo(answer) if args.memo else json.dumps(answer, indent=2, sort_keys=True, allow_nan=False))
    return EXITS[answer["state"]]


if __name__ == "__main__":
    raise SystemExit(main())
