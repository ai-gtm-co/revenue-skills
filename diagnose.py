"""Replay an offline inbound experiment and decide whether to request human review."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from connect import checkout
from workflows.ops_io import decode, read, require, write

STRESSES = ("base", "burst", "specialist_out", "minute_longer", "minute_shorter")


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def reproduce(base, packet, staffing, run):
    """Use trusted executable locations selected by the operator, never paths from evidence."""
    weekly = checkout(base, "weekly-close") / "process_events.py"
    router = checkout(base, "lead-routing") / "simulate.py"
    with TemporaryDirectory() as folder:
        temp = Path(folder).resolve()
        source, events, crew, replay = [temp / f"{name}.json" for name in ("source", "events", "crew", "run")]
        write(source, packet["source"])
        write(crew, staffing)
        for script, args, output, expected in (
            (weekly, ["--source", source], events, packet),
            (router, ["--events", events, "--staffing", crew], replay, run)
        ):
            require(script.resolve() == script and script.is_file(), "Check the selected tools.")
            result = subprocess.run([sys.executable, "-I", "-B", "-S", script, *args, "--save", output],
                                    cwd=temp, stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
            require(result.returncode == 0 and digest(decode(read(output))) == digest(expected),
                    "Replay mismatch.")
    require(run["schema"] == "staffing-replay/1" and run["policy_revision"] == "dispatch/1"
            and set(run["scenarios"]) == set(STRESSES) and run["staffing_digest"] == digest(staffing)
            and run["events_digest"] == digest(packet), "Check the experiment.")


def observed(packet):
    variants, rework, late, missing = defaultdict(list), [], [], []
    for c in packet["cases"]:
        lead = c["lead"]
        variants[tuple(c["variant"])].append(lead)
        repeats = {kind: n-1 for kind, n in Counter(c["variant"]).items() if n > 1}
        if repeats:
            rework.append(dict(lead=lead, repeats=repeats, evidence=c["evidence"]))
        if c["missing"]:
            missing.append(dict(lead=lead, queue=c["queue"], missing=c["missing"], evidence=c["evidence"]))
        if c["arrived_at"] and c["completed_at"]:
            span = datetime.fromisoformat(c["completed_at"]) - datetime.fromisoformat(c["arrived_at"])
            if span.total_seconds() > 60 * c["sla"]:
                late.append(dict(lead=lead, queue=c["queue"], evidence=c["evidence"],
                                 elapsed=int(span.total_seconds() // 60), sla=c["sla"],
                                 minutes=c["minutes_observed"], confidence=c["confidence"]))
    return dict(variants=[dict(path=list(path), leads=leads, count=len(leads))
                          for path, leads in variants.items()], repeated_steps=rework,
                meetings=packet["meetings"], missing=missing, late=late,
                late_by_queue=Counter(c["queue"] for c in late),
                late_recordings=[e["event_id"] for e in packet["events"] if e["late"]])


def metrics(plan):
    rows = plan["outcomes"]
    waits = sorted(r["wait"] for r in rows if r["wait"] is not None)
    failures = [r for r in rows if r["breached"] or r["unfinished"]]

    def percentile(p):
        return waits[(len(waits)*p + 99)//100 - 1] if waits else None

    return dict(available_minutes=plan["available_minutes"], used_minutes=plan["used_minutes"],
                cases=len(rows), known_waits=len(waits), total_wait=sum(waits), p50=percentile(50),
                p95=percentile(95), max_wait=percentile(100), breaches=sum(r["breached"] for r in rows),
                unfinished=sum(r["unfinished"] for r in rows), exceptions=failures,
                failures_by_queue=Counter(r["queue"] or "unknown" for r in failures),
                failures_by_reason=Counter(reason for r in failures for reason in r["reasons"]))


def compare(scenario):
    before, after = (metrics(scenario[p]) for p in ("edf", "matching"))
    require(before["available_minutes"] == after["available_minutes"], "Different capacity.")
    changes = []
    for a, b in zip(scenario["edf"]["outcomes"], scenario["matching"]["outcomes"], strict=True):
        require(a["lead"] == b["lead"], "Different demand.")
        if (a["start"], a["worker"], a["served_queue"]) != (b["start"], b["worker"], b["served_queue"]):
            changes.append(dict(lead=a["lead"], before=[a["worker"], a["start"], a["end"], a["served_queue"]],
                                after=[b["worker"], b["start"], b["end"], b["served_queue"]],
                                wait_delta=b["wait"] - a["wait"], evidence=a["evidence"]))
    support = (before["unfinished"] == after["unfinished"] == 0 and
               after["breaches"] < before["breaches"] and after["total_wait"] < before["total_wait"]
               and after["p95"] <= before["p95"] and after["max_wait"] <= before["max_wait"])
    return dict(edf=before, matching=after, displaced_work=changes, supports_change=support,
                demand_digest=scenario["demand_digest"])


def diagnose(packet, staffing, run):
    history = observed(packet)
    comparisons = {name: compare(run["scenarios"][name]) for name in STRESSES}
    blockers = [name for name, result in comparisons.items() if not result["supports_change"]]
    if history["missing"]:
        blockers.append("missing_observation")
    return dict(schema="inbound-diagnostic/1", state="WITHHOLD" if blockers else "RECOMMEND_REVIEW",
                recommendation=None if blockers else "Review simultaneous matching at each dispatch.",
                blockers=blockers, observed=history, comparisons=comparisons,
                baseline="edf", candidate="matching", policy_revision=run["policy_revision"],
                scope=run["scope"], as_of=packet["source"]["as_of"], evidence_digest=digest(run),
                events_digest=digest(packet), staffing_digest=digest(staffing),
                assumptions=["Fixed workload and access within each pair. No service interruption.",
                             "Keep transfer and approval times fixed. Wait includes blocked time.",
                             "SLA runs from arrival to completion. Unfinished waits stop at the horizon.",
                             "Nearest-rank wait percentiles omit unknown arrivals."],
                rollback="Keep or restore EDF if work is incomplete, breaches or total wait fail to fall, "
                         "p95 or maximum wait rises, or the evidence or staffing changes.",
                human_gate=True, authority="none", external_actions=0)


def main():
    parser = ArgumentParser(description=__doc__)
    for option in ("events", "staffing", "run", "tools-dir", "save"):
        parser.add_argument("--" + option, type=Path, required=True)
    args = parser.parse_args()
    try:
        inputs = [p.absolute() for p in (args.events, args.staffing, args.run)]
        raw = [read(path) for path in inputs]
        packet, staffing, run = map(decode, raw)
        reproduce(args.tools_dir.resolve(), packet, staffing, run)
        result = diagnose(packet, staffing, run)
        require(raw == [read(path) for path in inputs], "Changed inputs.")
        write(args.save.absolute(), result)
        print(json.dumps(dict(state=result["state"], authority="none", external_actions=0)))
        return 3 if result["blockers"] else 0
    except (OSError, ValueError, TypeError, OverflowError, KeyError, RecursionError, subprocess.SubprocessError):
        print(json.dumps(dict(state="INVALID", authority="none", external_actions=0)))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
