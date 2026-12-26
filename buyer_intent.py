"""Review fictional buyer replies, replay draft checks or score a blind offline exercise."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import connect
from route_evidence import digest, pin
from route_history import location
from workflows.buyer_evidence import FIELDS, OFFLINE, inspect_case, proposal, validate, verify
from workflows.buyer_tools import accepted, claims, decisions, extract, versions
from workflows.ops_io import Stop, decode, private, read, require, write


def example():
    first = dict(source="M101-1", edition="v1", speaker="buyer", occurred_at="2026-12-15T09:02:00Z",
                 received_at="2026-12-15T09:03:00Z", expires_at="2027-01-01T00:00:00Z",
                 text="Please send a quote for 12 seats. SSO is required.")
    last = dict(first, source="M101-2", occurred_at="2026-12-15T09:55:00Z", received_at="2026-12-15T09:56:00Z",
                text="Thanks ☕\r\nCorrection: please send a quote for 9 seats, not 12 seats.\r\n"
                     "SSO is required. Unsubscribe me from marketing emails.\r\n> " + first["text"])
    old = dict(id="original", evidence_sha256=digest(["Q-101", [first]]), expires_at="2026-12-20T12:00:00Z",
               purpose="requested_quote", seats=12, sso=True)
    new = dict(old, id="corrected", evidence_sha256=digest(["Q-101", [first, last]]), seats=9)
    return dict(schema="buyer-case/1", case_id="Q-101", fictional=True, as_of="2026-12-15T10:10:00Z",
                messages=[first, last], drafts=[old, new, dict(new, id="campaign", purpose="marketing")])


def review(base, case, item=None, choices=None, demo=False):
    validate(case)
    view = inspect_case(case, extract(base, case["messages"]))
    expected = proposal(case, view)
    if item is None:
        item = expected
    if demo:
        choices = decisions(item, "fictional-editor", dict.fromkeys(FIELDS, "accept"))
    try:
        fields = verify(case, view, item)
        selected = accepted(item, fields, choices)
    except (ValueError, KeyError, TypeError, AttributeError):
        return dict(state="INVALID", stop=view["stop"], restrictions=view["restrictions"],
                    next="Check the current proposal and decisions. Keep source restrictions.", **OFFLINE)
    reports = claims(base, case, selected, choices, view["stop"])
    hold = (selected.keys() != set(FIELDS) or view["stop"] in ("all", "unknown")
            or any(row["state"] == "HOLD" for row in reports))
    return dict(schema="buyer-review/1", case_id=case["case_id"], fictional=True, as_of=case["as_of"],
                state="HOLD" if hold else "REVIEW", proposal_sha256=digest(item), method=item["method"],
                template=expected, decisions=choices, accepted=selected, claims=reports,
                decision_template=decisions(item, "fictional-editor", dict.fromkeys(FIELDS, "withhold")),
                next="Keep restrictions. Review the cited bytes and each draft separately.",
                **{**view, "fields": fields}, **OFFLINE)


def run(args):
    base = location(args.tools_dir)
    files = {}

    def load(path):
        raw = read(path)
        files[path] = digest(raw)
        value = decode(raw)
        require(type(value) is dict, "Use a JSON object.")
        return value

    versions_before = versions(base)
    implementation = digest({name: digest(read(ROOT / name)) for name in (
        "buyer_intent.py", "workflows/buyer_evidence.py", "workflows/buyer_tools.py",
        "workflows/buyer_score.py", "workflows/ops_io.py", "route_evidence.py", "tools/routes.lock.json",
        "connect.py", "setup_routes.py")})
    command = args.command
    if command == "demo":
        dest = private(location(args.folder))
        require(not dest.exists() and dest.parent.is_dir(), "Choose a fresh private demonstration folder.")
        case = example()
        result = review(base, case, demo=True)
        # This is a separate branch decision. Never infer a buyer link from a route example.
        pin(base, ROOT, connect.ROUTES["correction"], connect.MODULES)
        route = connect.review(base, "correction", None)
        require(route["state"] in ("HOLD", "REVIEW") and not route["pending"], "Check the correction route.")
        result["independent_correction"] = route["receipt"]
    elif command == "review":
        result = review(base, load(location(args.case)),
                        load(location(args.proposal)) if args.proposal else None,
                        load(location(args.decisions)) if args.decisions else None)
    else:
        from workflows.buyer_score import blind, score
        cases = blind(load)
        if command == "blind":
            result = dict(schema="buyer-blind/1", cases=cases, state="READY", **OFFLINE)
        else:
            recorded = load(location(args.recorded)) if args.recorded else None
            result = score(base, cases, recorded, load)
    require(versions(base) == versions_before and all(digest(read(p)) == h for p, h in files.items()),
            "Restore the original inputs and locked companions.")
    result.update(implementation_sha256=implementation, tools=versions_before, fictional=True)
    if command == "demo":
        dest.mkdir(mode=0o700)
        for name, data in (("case", case), ("proposal", result["template"]),
                           ("decisions", result["decisions"]), ("report", result)):
            write(dest / (name + ".json"), data)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    actions = parser.add_subparsers(dest="command", required=True)
    for name in ("demo", "review", "blind", "score"):
        command = actions.add_parser(name, allow_abbrev=False)
        command.add_argument("--tools-dir", default=ROOT.parents[1] if ROOT.parent.name == "ai-gtm-co" else ROOT.parent)
        if name == "demo":
            command.add_argument("folder")
        if name == "review":
            command.add_argument("case")
            command.add_argument("--proposal")
            command.add_argument("--decisions")
        if name == "score":
            command.add_argument("--recorded")
    args = parser.parse_args()
    try:
        result = run(args)
    except Exception as error:
        message = str(error) if isinstance(error, Stop) else "Check local inputs, pins, byte limits and timestamps."
        result = dict(state="INVALID", stop="unknown", next=message, **OFFLINE)
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return {"INVALID": 2, "HOLD": 3}.get(result["state"], 0)


if __name__ == "__main__":
    raise SystemExit(main())
