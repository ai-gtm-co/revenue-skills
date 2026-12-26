"""Rehearse, prepare or replay four private Weekly Close comparisons offline."""
import argparse
from collections import Counter
import csv
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from route_evidence import KEY, digest
from route_history import location
from workflows.friday_baseline import REVISION, install, pilot, pipeline
from workflows.friday_fixture import (DATES, PLAN, SCENARIOS, SHEET, WEEKLY, clock, fixture,
                                      observations, spreadsheet)
from workflows.ops_io import Stop, csv_bytes, decode, private, read, require, write

METHODS = ("baseline", "proposed")
COUNTS = ("confirmed", "false_alarm", "cleared", "sampled_miss", "unresolved")
BLIND = ["case_id", "verdict", "cut_sha256"]
COMPLETED = ("verdicts.csv", "evidence.json")
REASONS = {"amount", "precision", "currency", "stage", "window", "membership", "missing-proof",
           "approved-change", "identity", "other"}


def rows(raw, headers):
    stream = csv.reader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    require(next(stream, []) == headers, "Check CSV headings.")
    data = {}
    for row in stream:
        require(len(row) == len(headers) and KEY.fullmatch(row[0]) and row[0] not in data,
                "Check record width and unique opaque IDs.")
        data[row[0]] = row[1:]
    return data


def token(value):
    return isinstance(value, str) and KEY.fullmatch(value)


def protocol(root, approval):
    raw = read(root / "plan.json")
    plan = decode(raw)
    require(plan.keys() == PLAN.keys() and plan["schema"] == PLAN["schema"], "Check the review plan.")
    if plan["fictional"] is True:
        require(approval is None and digest(plan) == digest(PLAN), "Keep the fictional protocol fixed.")
        return plan, digest(raw), None
    require(plan["fictional"] is False and approval and not approval.is_relative_to(root),
            "Supply separate private approval evidence for a non-fictional comparison.")
    people = [plan["selector"], plan["reviewer"], *plan["operators"]]
    require(type(plan["operators"]) is list and len(people) == len(set(people)) == 4
            and type(plan["sample"]) is int and 1 <= plan["sample"] <= 10000
            and type(plan["material_minor"]) is int and plan["material_minor"] > 0
            and set(plan["seeds"]) == set(DATES) and len(set(plan["seeds"].values())) == 4
            and all(token(v) for v in (*people, *plan["seeds"].values(), plan["scope"], plan["workspace"],
                                        plan["task"], plan["spreadsheet"])), "Check roles, seeds and materiality.")
    evidence = read(private(approval))
    grant = decode(evidence)
    require(set(grant) == {"approved", "consent", "retention", "independent_review", "scope",
                           "plan_sha256", "spreadsheet_sha256"} and grant["approved"] is True
            and grant["scope"] == plan["scope"] and grant["plan_sha256"] == digest(raw)
            and set(grant["spreadsheet_sha256"]) == set(DATES)
            and all(token(grant[k]) for k in ("consent", "retention", "independent_review")),
            "Check consent, retention, reviewer, scope and approved plan.")
    return plan, digest([digest(raw), digest(evidence)]), grant


def freeze(root, mode):
    """Detect any change between the first Friday and publication of the complete score."""
    names = ["spreadsheet.csv"]
    if mode == "score":
        names.extend(("candidates.csv", "lookup.csv", "blind.csv", "receipt.json", *COMPLETED))
    return {root / day / name: digest(read(root / day / name)) for day in DATES for name in names}


def check_reference(root, approval, reference, original):
    """The custodian records these hashes after review, outside the pre-review cut binding."""
    require(reference and not reference.is_relative_to(root) and reference != approval,
            "Supply a separate completed-review reference outside the collection.")
    raw = read(private(reference))
    expected = {day: {name: original[root / day / name] for name in COMPLETED} for day in DATES}
    require(decode(raw) == expected, "Completed review files differ from the separate reference.")
    original[reference] = digest(raw)


def replay_observations(folder, target, index, cut, selected, fictional, original):
    """Only the verified private copies go to the verdict reader and pilot."""
    target.mkdir(mode=0o700)
    if fictional:
        observations(target, index, cut, selected)
    for name in COMPLETED:
        path = folder / name
        raw = read(path)
        if fictional:
            require(raw == read(target / name), "Restore the original fictional verdicts and evidence.")
        else:
            require(digest(raw) == original[path], "Completed review changed during scoring.")
            write(target / name, raw)


def candidates(folder, receipt, index, plan, binding, grant, destination):
    proof = receipt["relationship"]["shared"]["population"]
    day = DATES[index]
    require(proof["state"] in ("HOLD", "REVIEW") and proof["workspace"] == plan["workspace"]
            and proof["scope"] == plan["scope"] and proof["cutoff"] == clock(day),
            "Check scope, cutoff and complete population evidence.")
    inputs = receipt["inputs"]
    snapshot = {name: read(folder / "packet" / name) for name in inputs}
    require({k: digest(v) for k, v in snapshot.items()} == inputs, "Packet changed during comparison.")
    policy = decode(snapshot["weekly-close/policy.json"])
    require(policy["synthetic"] is plan["fictional"] and policy["previous"] == clock(day, -7),
            "Check opening clock and fictional status.")
    current = rows(snapshot["weekly-close/current.csv"], WEEKLY)
    profile = decode(snapshot["weekly-close.columns.json"])
    require(all(t["fields"] == {k: k for k in WEEKLY} for t in profile["tables"].values()),
            "Use the canonical Weekly Close columns.")
    roster = decode(snapshot["crm-diff/steward/roster.json"])
    ids = set(current)
    for side in ("source", "staged", "current"):
        keys = list(current) if side == "current" else roster[side]["ids"]["deals"]
        require(len(keys) == len(set(keys)) == proof["counts"][side]
                and digest(sorted(keys)) == proof["ids_sha256"][side], "Canonical IDs differ from the close.")
        ids.update(keys)
    flags = {r["reference"] for r in proof["differences"]}
    refs = {k: "deal-" + digest([plan["workspace"], plan["scope"], k])[:24] for k in ids}
    require(len(set(refs.values())) == len(ids) and flags <= set(refs.values()), "Unmatched difference.")
    sheet = folder / "spreadsheet.csv"
    snapshot_id = digest(inputs)
    if plan["fictional"]:
        expected = spreadsheet(snapshot)
        raw = csv_bytes(SHEET, [[k, clock(day), snapshot_id, expected[k]] for k in sorted(ids)])
        if destination:
            write(sheet, raw)
        data = read(sheet)
        require(data == raw, "Restore the fictional spreadsheet calculation.")
    else:
        data = read(sheet)
        require(grant["spreadsheet_sha256"][day] == digest(data), "Spreadsheet differs from approval.")
    baseline = rows(data, SHEET)
    require(ids and set(baseline) == ids, "Spreadsheet must cover the entire canonical ID union.")
    cut = digest([REVISION, binding, snapshot_id, digest(data)])
    table, lookup = [], {}
    for key in sorted(ids):
        at, original, flag = baseline[key]
        require(at == clock(day) and original == snapshot_id and flag in ("0", "1"),
                "Check spreadsheet cutoff, snapshot and flags.")
        case = "c-" + digest([cut, key])[:24]
        lookup[case] = key
        material = key not in current or int(current[key][1]) >= plan["material_minor"]
        table.append([case, flag, int(refs[key] in flags), int(material)])
    files = {"lookup.csv": csv_bytes(["case_id", "deal_id"], lookup.items()),
             "candidates.csv": csv_bytes(["case_id", "baseline", "proposed", "material"], table)}
    for name, value in files.items():
        if destination:
            write(destination / name, value)
        else:
            require(read(folder / name) == value, "Restore the original lookup and candidates.")
    summary = dict(date=day, scenario_id=SCENARIOS[index] if plan["fictional"] else day,
                   snapshot_sha256=snapshot_id, cutoff=proof["cutoff"], population=len(ids),
                   disagreements=sum(int(a) != b for _, a, b, _ in table),
                   material=sum(m for *_, m in table), population_state=proof["state"],
                   route_state=receipt["state"], unknown_exposure=proof["unknown_exposure"],
                   exclusions_minor={unit: {k: m[k] for k in ("closed", "outside_rule_or_window")}
                                     for unit, m in proof["currency_minor"].items()})
    basis = [proof["mapping"], proof["source"], proof["staged"], policy["start"], policy["end"]]
    return summary, lookup, basis


def evidence_for(folder, plan, index, selected, binding):
    evidence = decode(read(folder / "evidence.json"))
    verdicts = rows(read(folder / "verdicts.csv"), BLIND)
    require(set(evidence) == {"fictional", "reviewer", "cut_sha256", "findings", "timing", "handoff"}
            and evidence["fictional"] is plan["fictional"] and evidence["reviewer"] == plan["reviewer"]
            and evidence["cut_sha256"] == binding and verdicts.keys() == selected.keys() == evidence["findings"].keys(),
            "Check original reviewer, cut and selected cases.")
    handoff = evidence["handoff"]
    require(set(handoff) == {"operator", "completed", "assistance", "edited_input", "other_systems"}
            and handoff["operator"] == plan["operators"][index // 2] and handoff["edited_input"] is False
            and all(type(handoff[k]) is bool for k in ("completed", "assistance"))
            and type(handoff["other_systems"]) is int and handoff["other_systems"] >= 0,
            "Check handoff, assistance and unchanged inputs.")
    timing = evidence["timing"]
    require(set(timing) == set(METHODS), "Supply both time records.")
    for record in timing.values():
        require(set(record) == {"task", "cut_sha256", "minutes", "first_answer_seconds"}
                and record["task"] == plan["task"] and record["cut_sha256"] == binding
                and type(record["minutes"]) is type(record["first_answer_seconds"]) is int
                and 0 < record["first_answer_seconds"] <= 60 * record["minutes"],
                "Record matched tasks and measured first answer and total times.")
    corrections, pending = set(), 0
    for case, (verdict, cut) in verdicts.items():
        finding = evidence["findings"][case]
        require(cut == binding and verdict in ("issue", "clear", "unsure")
                and set(finding) == {"reason", "proof", "correction"}
                and finding["reason"] in REASONS and token(finding["proof"]), "Check verdict and proof.")
        correction = finding["correction"]
        if correction is not None:
            require(verdict == "issue" and token(correction) and correction not in corrections,
                    "Reference a distinct correction for a confirmed issue only.")
            corrections.add(correction)
        if verdict == "issue":
            pending += correction is None
    return evidence, len(corrections), pending, verdicts


def errors(folder, verdicts, evidence):
    flags = rows(read(folder / "candidates.csv"), ["case_id", "baseline", "proposed", "material"])
    failures = Counter()
    for case, (verdict, _) in verdicts.items():
        for name, flag in zip(METHODS, flags[case][:2], strict=True):
            error = {("clear", "1"): "false_alarm", ("issue", "0"): "sampled_miss"}.get((verdict, flag))
            if error:
                failures[name, error, evidence["findings"][case]["reason"]] += 1
    return failures


def review(hub, root, temp, index, protocol_data, mode, original):
    plan, binding, grant = protocol_data
    day = DATES[index]
    folder = private(root / day)
    work = temp / day if mode == "prepare" else folder
    if mode == "prepare":
        work.mkdir(mode=0o700)
    packet = folder / "packet"
    if mode == "demo":
        fixture(temp / "starter", folder, index)
        path = packet / "controls.json"
        controls = decode(read(path))
        controls["weekly-close"]["population"].update(cutoff=clock(day),
            mapping=pipeline(hub, "mapping", packet)["mapping"])
        path.write_bytes((json.dumps(controls, indent=2) + "\n").encode())
    receipt = pipeline(hub, "run", packet)["receipt"]
    if mode != "score":
        write(work / "receipt.json", receipt)
    else:
        require(digest(decode(read(folder / "receipt.json"))) == digest(receipt), "Stale route receipt.")
    result, lookup, basis = candidates(folder, receipt, index, plan, binding, grant,
                                       work if mode != "score" else None)
    output = work / "blind.csv" if mode != "score" else temp / (day + ".csv")
    sample = pilot(hub, work, plan, day, "--out", output)
    blank = read(output)
    require(blank == read(work / "blind.csv"), "Restore the original blind sheet.")
    selected = {case: lookup[case] for case in rows(blank, BLIND)}
    cut = sample["cut_sha256"]
    result.update(cut_sha256=cut, selected=len(selected), by_group=sample["by_group"])
    reasons = Counter()
    if mode != "prepare":
        completed = folder
        if mode == "demo":
            observations(folder, index, cut, selected)
        else:
            completed = temp / day
            replay_observations(folder, completed, index, cut, selected, plan["fictional"], original)
        evidence, corrections, pending, verdicts = evidence_for(completed, plan, index, selected, cut)
        timing = evidence["timing"]
        score = pilot(hub, folder, plan, day, "--verdicts", completed / "verdicts.csv",
                      "--minutes", *(timing[m]["minutes"] for m in METHODS))
        require(score["cut_sha256"] == cut, "Cut changed during scoring.")
        counts = {m: {k: score["reviewed_counts"][m].get(k, 0) for k in COUNTS} for m in METHODS}
        reasons = errors(folder, verdicts, evidence)
        result.update(reviewed_counts=counts, selected_by_group=score["selected_by_group"],
                      corrections=corrections, uncorrected_issues=pending, unresolved=counts["baseline"]["unresolved"],
                      timing={m: {k: timing[m][k] for k in ("minutes", "first_answer_seconds")} for m in METHODS},
                      handoff={k: v for k, v in evidence["handoff"].items() if k != "operator"},
                      operator_number=1 + index // 2)
    return result, reasons, basis, receipt["inputs"]


def summarize(cuts, failures):
    totals = {k: sum(c[k] for c in cuts) for k in ("population", "selected", "disagreements", "material",
              "corrections", "uncorrected_issues", "unresolved")}
    totals["reviewed_counts"] = {m: {k: sum(c["reviewed_counts"][m][k] for c in cuts) for k in COUNTS}
                                 for m in METHODS}
    totals["minutes"] = {m: sum(c["timing"][m]["minutes"] for c in cuts) for m in METHODS}
    totals["unknown_deal_cuts"] = sum(c["unknown_exposure"]["deals"] for c in cuts)
    # Count distinct affected Fridays first. Never change the evaluation rule in response.
    recurring = [dict(method=r[0], error=r[1], reason=r[2],
                      fridays=sum(r in f for f in failures), cases=sum(f[r] for f in failures))
                 for r in set().union(*failures) if sum(r in f for f in failures) >= 2]
    recurring.sort(key=lambda row: (-row["fridays"], -row["cases"], row["reason"], row["method"], row["error"]))
    return totals, dict(recurring=recurring, top=recurring[0] if recurring else None, changes_applied=False)


def execute(args, temp):
    root, mode = private(args.folder), args.command
    require(args.reference is None or (mode == "score" and args.approval),
            "Use a completed-review reference only when scoring separately approved evidence.")
    if mode == "demo":
        require(not args.approval and not root.exists(), "Choose a fresh private demo folder without approval.")
        root.mkdir(mode=0o700)
        write(root / "plan.json", PLAN)
    protocol_data = protocol(root, args.approval)
    plan = protocol_data[0]
    require(mode != "prepare" or not plan["fictional"], "Prepare requires separately approved inputs.")
    original = {} if mode == "demo" else freeze(root, mode)
    if mode == "score" and not plan["fictional"]:
        check_reference(root, args.approval, args.reference, original)
    hub = install(args.tools_dir, temp)
    if mode == "demo":
        pipeline(hub, "init", temp / "starter")
    cuts, failures = [], []
    previous = basis = None
    for index in range(4):
        result, reasons, rules, inputs = review(hub, root, temp, index, protocol_data, mode, original)
        original.update({root / DATES[index] / "packet" / name: sha for name, sha in inputs.items()})
        require(previous is None or (previous == inputs["weekly-close/previous.csv"] and rules == basis),
                "Restore the previous closing bytes, fixed mapping and reporting basis.")
        previous, basis = inputs["weekly-close/current.csv"], rules
        cuts.append(result)
        failures.append(reasons)
    require(protocol_data == protocol(root, args.approval) and
            all(digest(read(path)) == sha for path, sha in original.items()), "Evidence changed during review.")
    report = dict(schema="four-fridays/1", fictional=plan["fictional"], revision=REVISION,
                  state="PREPARED" if mode == "prepare" else "SCORED", adoption="untested",
                  baseline="spreadsheet", proposed="close-population/1", cuts=cuts,
                  sample_per_agreement=plan["sample"], material_minor=plan["material_minor"],
                  basis="Reviewed cases only. Repeated IDs count once per cut. No extrapolation.",
                  authority="none", external_actions=0)
    if mode == "prepare":
        outputs = [(root / day / path.name, path) for day in DATES for path in (temp / day).iterdir()]
        require(all(not target.exists() for target, _ in outputs), "Use fresh private review destinations.")
        for target, path in outputs:
            write(target, read(path))
    else:
        report["totals"], report["diagnosis"] = summarize(cuts, failures)
    if mode == "demo":
        write(root / "results.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("command", choices=("demo", "prepare", "score"))
    parser.add_argument("folder")
    parser.add_argument("--approval", help="Separate approval record for supplied evidence.")
    parser.add_argument("--reference", help="External JSON of completed verdict and evidence hashes for approved score.")
    parser.add_argument("--tools-dir", default=ROOT.parents[1] if ROOT.parent.name == "ai-gtm-co" else ROOT.parent)
    args = parser.parse_args()
    try:
        args.folder = location(args.folder)
        args.tools_dir = location(args.tools_dir)
        args.approval = location(args.approval) if args.approval else None
        args.reference = location(args.reference) if args.reference else None
        with TemporaryDirectory(prefix="four-fridays-") as name:
            report = execute(args, Path(name).resolve())
    except Exception as error:
        message = str(error) if isinstance(error, Stop) else "Check private inputs, file types and local tools."
        report = dict(state="INVALID", next=message, authority="none", external_actions=0)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 2 if report["state"] == "INVALID" else 0


if __name__ == "__main__":
    raise SystemExit(main())
