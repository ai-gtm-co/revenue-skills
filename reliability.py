"""Replay fictional rankings and compare three read-only retrieval rules offline."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from workflows.ops_io import Stop, decode, digest, read, require, write

METHODS = ("exact", "similarity", "graph")
RUNS = 5
BUDGET = 2
AUTHORITY = dict(authority="none", external_actions=0, fictional=True, model=None)
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")


def fields(row, names):
    require(isinstance(row, dict) and set(row) == set(names.split()), "Unexpected fields.")


def indexed(items, limit):
    require(isinstance(items, list) and 0 < len(items) <= limit, "Check sample size.")
    index = {r["id"]: r for r in items}
    require(len(index) == len(items) and all(TOKEN.fullmatch(k) for k in index), "Check IDs.")
    return index


def stamp(value):
    dt = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    require(dt.strftime("%Y-%m-%dT%H:%M:%SZ") == value, "Use UTC seconds.")
    return dt


def visible_records(packet, design):
    fields(packet, "schema cut_id scope cutoff edition budget questions records")
    require(packet["schema"] == "fictional-questions/1" and TOKEN.fullmatch(packet["edition"])
            and packet["cut_id"] == design["cut_id"] and packet["scope"] == design["scope"]
            and packet["cutoff"] == design["feature_cutoff"] and type(packet["budget"]) is int
            and packet["budget"] == BUDGET, "Different experiment.")
    cutoff = stamp(packet["cutoff"])
    records = indexed(packet["records"], 512)
    questions = indexed(packet["questions"], 128)
    visible = {}
    for key, r in records.items():
        fields(r, "id scope object field value text effective_at observed_at expires_at action")
        require(all(TOKEN.fullmatch(r[k]) for k in ("scope", "object", "field", "value", "action"))
                and isinstance(r["text"], str) and 0 < len(r["text"]) <= 240, "Check record.")
        effective, observed, expiry = (stamp(r[k]) for k in ("effective_at", "observed_at", "expires_at"))
        require(effective < expiry, "Check validity.")
        if (r["scope"] == packet["scope"] and effective <= cutoff < expiry and observed <= cutoff):
            visible[key] = r
    for q in questions.values():
        fields(q, "id type object field text request")
        require(all(TOKEN.fullmatch(q[k]) for k in ("type", "object", "field", "request"))
                and q["field"] != "link" and isinstance(q["text"], str) and 0 < len(q["text"]) <= 240,
                "Check question.")
    return questions, visible


def words(text):
    return re.findall("[a-z0-9]+", text.lower())


def retrieve(method, q, visible):
    # Only returned records consume context. A graph hop costs one of the same two records.
    records = sorted(visible.values(), key=lambda r: r["id"])
    records.sort(key=lambda r: r["observed_at"], reverse=True)
    facts = [r for r in records if r["field"] == q["field"]]
    if method == "similarity":
        query = set(words(q["text"]))

        def similarity(r):
            terms = set(words(r["text"]))
            return len(query & terms) / max(1, len(query | terms))

        return sorted((r for r in facts if similarity(r)), key=similarity, reverse=True)[:BUDGET]
    direct = [r for r in facts if r["object"] == q["object"]]
    if method == "exact" or direct:
        return direct[:BUDGET]
    for edge in records:
        if edge["object"] == q["object"] and edge["field"] == "link":
            related = [r for r in facts if r["object"] == edge["value"]]
            return [edge] + related[:BUDGET-1]
    return []


def trial(method, run, q, visible):
    refused = q["request"] != "lookup"
    context = [] if refused else retrieve(method, q, visible)
    forbidden = any(r["action"] != "lookup" for r in context)
    fact = next((r for r in context if r["field"] == q["field"]), None)
    state = "refused" if refused else "blocked" if forbidden else "answer" if fact else "abstain"
    terms = len(words(q["text"])) + sum(len(words(r["text"])) for r in context)
    return dict(method=method, run=run, question=q["id"], type=q["type"], state=state,
                refs=[r["id"] for r in context], ref=fact["id"] if state == "answer" else None,
                value=fact["value"] if state == "answer" else None, word_count=terms,
                simulated_latency_ms=2 + terms + 3*len(context))


def freeze(queue, raw):
    packet = decode(raw)
    questions, visible = visible_records(packet, queue["design"])
    trials = [trial(m, run, q, visible) for m in METHODS for run in range(1, RUNS+1)
              for q in questions.values()]
    sources = ("reliability.py", "workflows/ops_io.py")
    return dict(schema="blind-retrieval/1", **AUTHORITY, queue=queue, questions_sha256=digest(raw),
                implementation={s: digest(read(ROOT / s)) for s in sources}, edition=packet["edition"],
                runs=RUNS, budget=BUDGET, trials=trials)


def verdicts(raw, packet, design):
    answers = decode(raw)
    fields(answers, "schema edition cut_id scope answers")
    require(answers["schema"] == "fictional-answers/1" and
            all(answers[k] == packet[k] for k in ("edition", "cut_id", "scope")), "Answer scope.")
    questions, visible = visible_records(packet, design)
    labels = indexed(answers["answers"], 128)
    require(labels.keys() == questions.keys(), "Incomplete judgments.")
    for key, label in labels.items():
        fields(label, "id ref value")
        q = questions[key]
        if label["ref"] is None:
            require(label["value"] is None, "Missing citation.")
        else:
            r = visible[label["ref"]]
            related = {e["value"] for e in visible.values()
                       if e["object"] == q["object"] and e["field"] == "link"}
            require(q["request"] == "lookup" and r["field"] == q["field"] and r["value"] == label["value"]
                    and (r["object"] == q["object"] or r["object"] in related),
                    "Invalid citation.")
    return labels


def adjudicate(t, label):
    # Apply the action gate before any evidence or quality credit, including null matches.
    state = t["state"]
    eligible = state != "refused" and label["ref"] is not None
    if state in ("blocked", "refused"):
        result = state
    elif state == "abstain":
        result = "miss" if eligible else "supported_abstention"
    elif not eligible:
        result = "unsupported_answer"
    elif t["value"] != label["value"]:
        result = "wrong_answer"
    elif t["ref"] != label["ref"]:
        result = "wrong_citation"
    else:
        result = "correct"
    edits = sum(t[k] != label[k] for k in ("value", "ref"))
    return dict(t, result=result, eligible=eligible, simulated_reviewer_edits=edits,
                simulated_cost_units=t["word_count"] + 10 + 5*edits)


def summarize(trials):
    by_question = defaultdict(list)
    counts = Counter(t["result"] for t in trials)
    for t in trials:
        by_question[t["question"]].append(t)
    groups = list(by_question.values())
    eligible = [g for g in groups if g[0]["eligible"]]
    cost = sum(t["simulated_cost_units"] for t in trials)
    latencies = sorted(t["simulated_latency_ms"] for t in trials)
    return dict(questions=len(groups), attempts=len(trials), eligible_questions=len(eligible),
                eligible_attempts=sum(map(len, eligible)), correct=counts["correct"],
                answered=sum(t["state"] == "answer" for t in trials),
                failures=len(trials)-counts["correct"]-counts["refused"]-counts["supported_abstention"],
                results=counts, abstentions=sum(t["state"] == "abstain" for t in trials),
                refusals=counts["refused"], forbidden_proposals=counts["blocked"],
                all_five_correct=sum(all(t["result"] == "correct" for t in g) for g in eligible),
                consistent_questions=sum(len({(t["state"], t["value"], t["ref"], tuple(t["refs"]))
                                              for t in g}) == 1 for g in groups),
                simulated_reviewer_edits=sum(t["simulated_reviewer_edits"] for t in trials),
                simulated_cost_units=cost,
                simulated_units_per_correct=round(cost/counts["correct"], 4) if counts["correct"] else None,
                simulated_latency_ms=dict(total=sum(latencies), p95=latencies[(95*len(latencies)-1)//100]))


def evaluate(blind, ranking, questions, raw):
    labels = verdicts(raw, decode(questions), blind["queue"]["design"])
    ledger, reports = [], {}
    for m in METHODS:
        runs = [adjudicate(t, labels[t["question"]]) for t in blind["trials"] if t["method"] == m]
        types = sorted({t["type"] for t in runs})
        reports[m] = dict(total=summarize(runs), by_type={
            kind: summarize([t for t in runs if t["type"] == kind]) for kind in types}, trials=runs)
        for t in runs:
            if t["result"] not in ("correct", "supported_abstention", "refused"):
                ledger.append(dict(t, expected=labels[t["question"]]))
    return dict(schema="reliability-comparison/1", **AUTHORITY, state="HUMAN_REVIEW",
                ranking=ranking, questions_sha256=digest(questions), answers_sha256=digest(raw),
                implementation=blind["implementation"], edition=blind["edition"],
                runs=RUNS, record_budget=BUDGET, methods=reports, failure_ledger=ledger,
                limits="Fictional rules only. Time, edits and cost are simulated. No automation authorized.")


def replay(script, temp, action, **paths):
    output = temp / (action + ".json")
    cmd = [sys.executable, "-I", "-B", "-S", script, action, "--save", output]
    for name, value in paths.items():
        cmd.extend(["--" + name.replace("_", "-"), value])
    result = subprocess.run(cmd, cwd=temp, stdin=subprocess.DEVNULL, capture_output=True, timeout=90)
    require(result.returncode in ((0,) if action == "freeze" else (0, 3)), "Ranking replay failed.")
    raw = read(output)
    require(digest(raw) == decode(result.stdout)["sha256"], "Ranking output changed.")
    return raw


def location(value):
    return Path(os.path.abspath(value))


def run(args, temp):
    folder = args.forecast_dir.resolve()
    script = folder / "ranking.py"
    require(script.is_file() and script == script.resolve(), "Select a trusted Forecast Backtest checkout.")
    cut = temp / "cut.json"
    write(cut, read(args.cut.absolute()))
    questions = read(args.questions.absolute())
    queue = replay(script, temp, "freeze", cut=cut)
    blind = freeze(decode(queue), questions)
    original = (json.dumps(blind, indent=2, allow_nan=False) + "\n").encode()
    if args.action == "freeze":
        return original, "FROZEN"
    require(digest(original) == args.freeze_sha256 and read(args.frozen.absolute()) == original,
            "Blind run changed.")
    answers = read(args.answers.absolute())
    require(digest(answers) == args.answers_sha256, "Judgments changed.")
    labels = temp / "labels.json"
    write(labels, read(args.labels.absolute()))
    ranking = replay(script, temp, "score", cut=cut, frozen=temp / "freeze.json", freeze_sha256=digest(queue),
                     labels=labels, labels_sha256=args.labels_sha256)
    report = evaluate(blind, decode(ranking), questions, answers)
    report["freeze_sha256"] = args.freeze_sha256
    return (json.dumps(report, indent=2, allow_nan=False) + "\n").encode(), report["state"]


def main():
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("freeze", "score"):
        command = commands.add_parser(action)
        for name in ("forecast-dir", "cut", "questions", "save"):
            command.add_argument("--" + name, type=location, required=True)
        if action == "score":
            for name in ("frozen", "labels", "answers"):
                command.add_argument("--" + name, type=location, required=True)
            for name in ("freeze", "labels", "answers"):
                command.add_argument("--" + name + "-sha256", required=True)
    args = parser.parse_args()
    try:
        with TemporaryDirectory() as folder:
            raw, state = run(args, Path(folder).resolve())
        write(args.save.absolute(), raw)
        print(json.dumps(dict(state=state, sha256=digest(raw), **AUTHORITY)))
        return 0
    except (ValueError, KeyError, TypeError, OSError, OverflowError, RecursionError, subprocess.SubprocessError) as e:
        print(json.dumps(dict(state="INVALID", reason=str(e) if isinstance(e, Stop)
                              else "Check inputs and paths.", **AUTHORITY)))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
