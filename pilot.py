"""Evaluate a fictional process inventory with two trusted local companions."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from connect import checkout
from workflows.ops_io import decode, digest, read, require

INVENTORY = ROOT / "examples/pilot/inventory.json"
SOURCES = {
    "dispatch": ("docs/inbound.md", "ef623c9e36d8bc556b8197cb8434513862a4014c331d0867131e734eefe5a087"),
    "lookup": ("examples/reliability/answers.json", "62f45c84b8ed1a7f7dbce08bc469d8686fb5858324c650f0f080e158c39d1e74"),
    "close": ("examples/quarter/register.json", "0a0de44e484c67169fe5cdd5b459ebeca54c954104e05900a95fcc1edb380ebc"),
}
COST_PIN = "797198f62d020c7e3fbf30fff10a4ceae9a01117a8f0249615a61877f6932d97"
PROPOSALS = {"dispatch": "assist", "lookup": "standardize", "close": "defer"}


def fingerprint(obj):
    return digest(json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())


def text(value):
    return type(value) is str and value.isprintable() and 0 < len(value.strip()) <= 300


def validate(row):
    required = set("task manual_control_tested review_budget_minutes change_hours volume human_fallback".split())
    require(type(row) is dict and required <= row.keys() <= required | {"objective", "owner", "data_rights"},
            "Discovery fields")
    for key in ("objective", "owner"):
        value = row.get(key)
        require(value is None or type(value) is str and (not value.strip() or text(value)), key)
        if not value or value.strip().casefold() in {"", "none", "unknown", "unassigned", "n/a", "tbd"}:
            row[key] = None
    for key in ("manual_control_tested", "data_rights"):
        require(type(row.get(key)) is bool or row.get(key) is None, key)
    for key in ("review_budget_minutes", "change_hours", "volume"):
        require(type(row[key]) is int and 0 <= row[key] <= 10**7, key)
    require(text(row["task"]) and text(row["human_fallback"]), "Process")


def measure(process, raw):
    """Extract only after matching the reviewed edition."""
    if process == "dispatch":
        # Reviewed transcription of the observed paragraph, excluding the simulated table.
        return dict(unit="lead", locator="Read the report / observed", total=6, complete=6,
                    exception="repeated transfer", exceptions=["L4"], caveat="E3 was logged late.")
    if process == "lookup":
        rows = decode(raw)["answers"]
        missing = [r["id"] for r in rows if r["ref"] is None]
        return dict(unit="question", locator="answers[].ref", total=len(rows), complete=len(rows),
                    exception="no reference including forbidden requests", exceptions=missing)
    cuts = decode(raw)["cuts"]
    short = [r["id"] for r in cuts if len(r["pages"]) < 2]
    return dict(unit="weekly cut", locator="cuts[].pages", total=len(cuts), complete=len(cuts)-len(short),
                exception="page absent at original cut", exceptions=short)


def assess(row, evidence, scenarios):
    checks = {}

    def gate(name, passed, repair, retest):
        checks[name] = dict(score=int(bool(passed)))
        if not passed:
            checks[name].update(remediation=repair, retest=retest)

    gate("objective", row.get("objective"), "Name the outcome and guardrail.",
         "Have the owner restate both against a baseline.")
    gate("ownership", row.get("owner"), "Assign an accountable lead.",
         "Confirm the named lead accepts a sample escalation.")
    gate("event_quality", evidence and evidence["complete"] == evidence["total"],
         "Restore the reviewed source and recover missing records.",
         "Reconcile every expected record at the original cut in a fresh sample.")
    gate("access", row.get("data_rights") is True, "Obtain a scoped grant.",
         "Verify current approval and test an out-of-scope denial.")
    gate("controls", row["manual_control_tested"], "Document the manual checkpoint.",
         "Replay a rejected case and confirm the human can restore the queue.")
    gate("exception_rate", evidence and 5 * len(evidence["exceptions"]) <= evidence["total"],
         "Classify exceptions and narrow eligibility.",
         "Review a fresh complete sample. At most one in five may need escalation.")
    gate("owner_capacity", row.get("owner") and scenarios
         and row["review_budget_minutes"] >= scenarios["conservative"]["review_minutes"],
         "Reserve reviewer time or reduce volume.",
         "Compare available minutes to conservative review minutes for the same 90 days.")
    gate("change_burden", row["change_hours"] <= 8, "Split training into smaller changes.",
         "Rehearse the revised checklist in eight staff hours or less.")
    return checks


def source(checker, path, label, expected):
    raw = read(path) if path.exists() else None
    return checker.inspect(label, expected, raw), raw


def packet(inventory, evidence_dir, assumptions, costs, checker):
    inventory_bytes = read(inventory)
    rows = decode(inventory_bytes)
    require(type(rows) is dict and rows.keys() == SOURCES.keys(), "Process roster")
    # Preserve the reviewed edition even if a code change produces identical scores.
    edition = dict(inventory_sha256=digest(inventory_bytes), implementation_sha256={
        "revenue-skills/pilot.py": digest(read(Path(__file__).resolve())),
        "forecast-backtest/pilot_cost.py": digest(read(Path(costs.__file__).resolve())),
        "sales-claim-checker/pilot_memo.py": digest(read(Path(checker.__file__).resolve())),
    })
    cost_ref, raw = source(checker, assumptions, "forecast-backtest/forecast/examples/pilot.json", COST_PIN)
    book = decode(raw) if cost_ref["status"] == "MATCH" else None
    sources, cases = {"assumptions": cost_ref}, {}
    for key, (label, pin) in SOURCES.items():
        row = rows[key]
        validate(row)
        sources[key], raw = source(checker, evidence_dir / label, "revenue-skills/" + label, pin)
        observed = measure(key, raw) if sources[key]["status"] == "MATCH" else None
        models = costs.compare(book, row["volume"])["options"] if book else dict.fromkeys(costs.OPTIONS)
        cases[key] = dict(discovery=row, observation=observed, simulations=models,
                          readiness={k: assess(row, observed, v) for k, v in models.items()})
    return dict(schema="pilot-review/1", fictional=True, authority="none", external_actions=0,
                days=90, currency="USD", edition=edition, sources=sources, designs=checker.DESIGNS, cases=cases,
                instructions="Choose one option per process and give a reason. Cite a gate or an assumption "
                             "that would reverse your choice. A choice cannot override a failed gate.")


def ballot(data):
    return dict(packet_sha256=fingerprint(data), reviewer=None,
                decisions={key: dict(choice=None, reason=None) for key in data["cases"]})


def agreement(data, left, right):
    template = ballot(data)
    for vote in (left, right):
        require(type(vote) is dict and vote.keys() == template.keys() and text(vote["reviewer"])
                and vote["packet_sha256"] == template["packet_sha256"]
                and type(vote["decisions"]) is dict and vote["decisions"].keys() == data["cases"].keys(), "Ballot")
        for key, item in vote["decisions"].items():
            require(type(item) is dict and item.keys() == {"choice", "reason"} and text(item["reason"])
                    and item["choice"] in data["cases"][key]["simulations"], "Decision")
    require(left["reviewer"].strip().casefold() != right["reviewer"].strip().casefold(), "Reviewers")
    differences = {k: [a, right["decisions"][k]] for k, a in left["decisions"].items()
                   if a["choice"] != right["decisions"][k]["choice"]}
    total = len(data["cases"])
    return dict(schema="pilot-agreement/1", packet_sha256=template["packet_sha256"], fictional=True,
                edition=data["edition"],
                matches=total-len(differences), total=total, disagreements=differences,
                next_step="Resolve rubric differences and repeat blind review." if differences else "Review controls.",
                independence="unverified", authority="none", external_actions=0)


def report(data, checker, overrides):
    choices, memos = {}, {}
    for pair in overrides or []:
        key, option = pair.split("=")
        require(key in data["cases"] and key not in choices
                and option in data["cases"][key]["simulations"], "Choice")
        choices[key] = option
    for key, case in data["cases"].items():
        option = choices.get(key, PROPOSALS[key])
        memos[key] = checker.memo(key, case["discovery"], data["sources"], case["observation"],
                                  case["simulations"][option], case["readiness"][option], option)
    return dict(schema="pilot-memo/1", packet_sha256=fingerprint(data), fictional=True,
                edition=data["edition"], sources=data["sources"],
                discovery_inputs={k: v["discovery"] for k, v in data["cases"].items()},
                memos=memos, days=90, currency="USD", reviewer_results=None, authority="none", external_actions=0)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--tools-dir", type=Path, default=ROOT.parents[1])
    parser.add_argument("--inventory", type=Path, default=INVENTORY)
    parser.add_argument("--evidence-dir", type=Path, default=ROOT)
    parser.add_argument("--assumptions", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--choose", action="append", metavar="PROCESS=OPTION")
    mode.add_argument("--blind", action="store_true")
    mode.add_argument("--compare", nargs=2, type=Path, metavar=("LEFT", "RIGHT"))
    args = parser.parse_args()
    try:
        base = args.tools_dir.resolve()
        forecast = checkout(base, "forecast-backtest")
        claims = checkout(base, "sales-claim-checker")
        sys.path[:0] = [str(forecast), str(claims)]
        import pilot_cost
        import pilot_memo
        data = packet(args.inventory.resolve(), args.evidence_dir.resolve(),
                      (args.assumptions or pilot_cost.EXAMPLE).resolve(), pilot_cost, pilot_memo)
        if args.blind:
            output = dict(packet=data, ballot=ballot(data))
        elif args.compare:
            output = agreement(data, *(decode(read(p.resolve())) for p in args.compare))
        else:
            output = report(data, pilot_memo, args.choose)
        print(json.dumps(output, indent=2, allow_nan=False))
    except (ValueError, OSError, TypeError, KeyError, ImportError, RecursionError):
        parser.error("Check the trusted companions, inventory, choices and review inputs.")
