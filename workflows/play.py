"""Run a revenue review agenda without forwarding data or writing to source systems."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from library import CATALOG, INVENTORY, ROOT, checked, evaluate, plain, rt

HERE = Path(__file__).resolve().parent


def recipes():
    plays = rt.load(HERE / "plays.json")
    catalog = rt.index(plays)
    assigned = []
    for p in plays:
        seen = set()
        for step in p["steps"]:
            name, parents = step["skill"], step["after"]
            if (name not in CATALOG or name in seen or not set(parents) <= seen
                    or len(set(parents)) != len(parents)):
                raise ValueError("Review the step order")
            seen.add(name)
            assigned.append(name)
    if sorted(assigned) != sorted(CATALOG):
        raise ValueError("The primary agendas must cover each skill once")
    return catalog


def template(play):
    return dict(version="gtm.review/1", jobs=[
        dict(skill=s["skill"], files=[s["skill"] + "/" + f for f in CATALOG[s["skill"]]["input"].split()])
        for s in play["steps"]])


def inputs(play, agenda):
    if agenda is None:
        return {s["skill"]: [] for s in play["steps"]}
    path = plain(agenda)
    if path.stat().st_size > 65536:
        raise ValueError("Agenda too large")
    plan = rt.load(path)
    if (type(plan) is not dict or set(plan) != {"version", "jobs"} or plan["version"] != "gtm.review/1"
            or type(plan["jobs"]) is not list or len(plan["jobs"]) != len(play["steps"])):
        raise ValueError("Check agenda")
    jobs = {}
    for job, step in zip(plan["jobs"], play["steps"], strict=True):
        key = step["skill"]
        if (type(job) is not dict or job.keys() != {"skill", "files"} or job["skill"] != key
                or type(job["files"]) is not list or len(job["files"]) != len(CATALOG[key]["input"].split())):
            raise ValueError("Check agenda step")
        files = []
        for value in job["files"]:
            if type(value) is not str or not value or Path(value).anchor or ".." in Path(value).parts:
                raise ValueError("Use local relative paths")
            source = plain(path.parent / value)
            if not source.is_relative_to(path.parent) or source in files:
                raise ValueError("Ambiguous input")
            files.append(source)
        jobs[key] = files
    return jobs


def practice_files(name):
    base = ROOT / "skills" / name
    if (base / "references/input.schema.json").is_file():
        return [base / "examples/repaired.json"]
    selected = []
    for filename in CATALOG[name]["input"].split():
        other = HERE / "practice" / name / filename
        selected.append(plain(other if other.is_file() else base / "examples" / filename))
    return selected


def summary(name, paths, *, scopes=None):
    base = ROOT / "skills" / name
    if (base / "references/input.schema.json").is_file():
        data = rt.load(paths[0] if paths else base / "examples/input.json")
        result = evaluate(name, data, aggregate=True)
        if scopes is not None:
            scopes.add((data["scope"], data["as_of"], data["currency"]))
            if len(scopes) > 1:
                raise ValueError("Inconsistent scope, cutoff or currency")
        return {k: result[k] for k in ("owner", "state", "metrics", "issues", "held", "total", "next",
                                       "population", "as_of", "currency")}
    for key in ("handoff.py", "handoff_runtime.py", "run.py" if CATALOG[name]["engine"] == "python" else "run.mjs"):
        checked(base / "scripts" / key, INVENTORY["units"][name]["files"])
    env = {k: v for k, v in os.environ.items() if k.upper() in
           {"PATH", "PATHEXT", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "TEMP", "TMP"}}
    task = subprocess.run([sys.executable, "-I", "-B", "-S", str(base / "scripts/handoff.py"),
                           *(paths or ["--demo"])], env=env, capture_output=True, timeout=75)
    if task.returncode or task.stderr:
        raise ValueError("Failed handoff")
    data = json.loads(task.stdout)
    if (data["mode"] != ("local" if paths else "synthetic") or data["skill"] != name or
            data["authority"] != "none" or data["external_actions"] != 0):
        raise ValueError("Unexpected handoff")
    return {k: data[k] for k in ("owner", "state", "metrics", "next")}


def review(play, agenda=None, *, practice=False):
    if practice and agenda is not None:
        raise ValueError("Choose one source")
    jobs = inputs(play, agenda)
    steps, blocked, scopes = [], {}, set()
    for step in play["steps"]:
        name = step["skill"]
        waits = sorted({issue for parent in step["after"] for issue in blocked[parent]})
        line = dict(skill=name, question=step["ask"])
        if waits:
            # The downstream file is never parsed, and a waiting check has no numeric result.
            line.update(state="WAIT", waiting_for=waits)
            blocked[name] = waits
        else:
            paths = practice_files(name) if practice else jobs[name]
            result = summary(name, paths, scopes=scopes)
            if result["state"] not in ("HOLD", "REVIEW"):
                raise ValueError("Unknown review state")
            line.update(result)
            blocked[name] = [name] if result["state"] == "HOLD" else []
        steps.append(line)
    counts = {k: sum(r["state"] == k for r in steps) for k in ("HOLD", "REVIEW", "WAIT")}
    return dict(schema="review-play/1", play=play["id"], mode="local" if agenda else "synthetic",
                scenario="practice" if practice else "local" if agenda else "exceptions",
                question=play["question"], authority="none", external_actions=0,
                state="HOLD" if counts["HOLD"] else "REVIEW", counts=counts, steps=steps,
                decision=play["decision"])


def main():
    catalog = recipes()
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("play", choices=catalog, nargs="?")
    action = cli.add_mutually_exclusive_group()
    action.add_argument("--demo", action="store_true", help="Practice with exceptions and dependent checks")
    action.add_argument("--practice", action="store_true", help="Run the independent reviewable exercise")
    action.add_argument("--plan", action="store_true", help="Show a blank input agenda")
    action.add_argument("--agenda", type=Path, help="Use a reviewed, ordered agenda")
    opt = cli.parse_args()
    if not opt.play and not (opt.demo or opt.plan or opt.agenda or opt.practice):
        print("\n".join(p["id"].ljust(14) + p["title"] for p in catalog.values()))
        return
    if not opt.play or not (opt.demo or opt.plan or opt.agenda or opt.practice):
        cli.error("Choose a play and one of --demo, --practice, --plan or --agenda")
    try:
        play = catalog[opt.play]
        data = template(play) if opt.plan else review(play, opt.agenda, practice=opt.practice)
        print(json.dumps(data, indent=2, allow_nan=False))
    except (OSError, ValueError, TypeError, KeyError, RecursionError, OverflowError, subprocess.SubprocessError):
        cli.error("Check the agenda and the local input files for this play")


if __name__ == "__main__":
    main()
