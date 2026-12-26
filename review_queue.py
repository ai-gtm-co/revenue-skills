"""Build a local agenda from explicit decision receipts and a separate list of expected checks."""
from argparse import ArgumentParser
from collections import Counter
from html import escape
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "workflows" / "review-index.json"
COLUMNS = {"schema", "workflow", "owner", "edition", "mode", "authority", "external_actions",
           "checked", "unchecked", "state", "facts", "next"}
STATES = ("MISSING", "INVALID", "UNVERIFIED", "HOLD", "REVIEW")
MODES = ("example", "supplied")


def require(condition):
    if not condition:
        raise ValueError("Check the receipt set")


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs))
    return obj


def reject(_value):
    raise ValueError("Unexpected value")


def read(path):
    file = Path(os.path.abspath(path))
    require(file.suffix == ".json" and file.is_file() and file.resolve() == file)
    with file.open("rb") as stream:
        raw = stream.read(262145)
    require(0 < len(raw) <= 262144)
    obj = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique, parse_constant=reject, parse_float=reject)
    require(isinstance(obj, dict))
    return obj


def validate(item, index, mode):
    key = item["workflow"]
    spec = index["workflows"][key]
    require(item["schema"] == "revenue-decision/1" and item["edition"] == spec.get("edition", index["edition"])
            and item["owner"] == spec["owner"] and item["mode"] == mode
            and item["authority"] == "none" and type(item["external_actions"]) is int
            and item["external_actions"] == 0 and item["unchecked"] == spec["unchecked"]
            and item["state"] in STATES[1:] and isinstance(item["next"], str) and item["next"].strip())
    if item["state"] in {"REVIEW", "HOLD"}:
        require(set(item) == COLUMNS | {"input_sha256"} and re.fullmatch(r"[a-f0-9]{64}", item["input_sha256"])
                and item["checked"] == spec["checked"] and isinstance(item["facts"], dict)
                and set(item["facts"]) == set(spec["facts"]))
    else:
        require(set(item) == COLUMNS | {"reason"} and re.fullmatch(r"[A-Z_]+", item["reason"])
                and item["checked"] == [] and item["facts"] == {})
    return key


def agenda(index, expected, receipts, slots, mode):
    # One snapshot per workflow. An identical receipt can safely appear twice.
    require(1 <= len(expected) == len(set(expected)) <= 16 and 0 <= slots <= 16
            and set(expected) <= set(index["workflows"]) and len(receipts) <= 64)
    seen = {}
    for item in receipts:
        key = validate(item, index, mode)
        require(key in expected and (key not in seen or seen[key] == item))
        seen[key] = item
    # A slot places a topic on the agenda. The outcome never grants approval.
    rows = []
    for key in expected:
        meta = index["workflows"][key]
        state = seen.get(key, {}).get("state", "MISSING")
        rows.append(dict(workflow=key, title=meta["title"], owner=meta["owner"], state=state,
                         action=(meta["recover"] if state in STATES[:3] else meta["discuss"]),
                         outside_scope=meta["unchecked"][0]))
    # Retain the operator's priority within each class of work.
    rows.sort(key=lambda row: STATES.index(row["state"]))
    for i, row in enumerate(rows):
        row["slot"] = i + 1 if i < slots else None
    counts = Counter(r["state"] for r in rows)
    state = "UNVERIFIED" if any(counts[s] for s in STATES[:3]) else "HOLD" if counts["HOLD"] else "REVIEW"
    return dict(schema="revenue-agenda/1", mode=mode, state=state, expected=len(expected),
                distinct=len(seen), repeated=len(receipts) - len(seen), counts=dict(counts), slots=slots,
                waiting=max(0, len(rows) - slots), authority="none", external_actions=0, topics=rows)


def page(report):
    # Render only approved local labels, validated enums and counts. No free text, IDs or values from receipts.
    summary = "Fictional records" if report["mode"] == "example" else "Supplied receipts"
    rows = []
    for item in report["topics"]:
        place = "Later" if item["slot"] is None else f'{item["slot"]:02d}'
        state = item["state"]
        rows.append(f'<li><div class="slot">{place}</div><div><span class="{state}">{state}</span>'
                    f'<h2>{escape(item["title"])}</h2><b>{escape(item["owner"])}</b></div>'
                    f'<div><p>{escape(item["action"])}</p><small>Outside scope · {escape(item["outside_scope"])}</small></div></li>')
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; font-src data:">
<title>Revenue review · {summary}</title><style>{(ROOT / "docs" / "design" / "fonts.css").read_text(encoding="utf-8")}
*{{box-sizing:border-box}}body{{max-width:1100px;margin:0 auto;padding:clamp(18px,6vw,74px);font:16px/1.5 Geist,Arial,sans-serif;color:#0e142a}}
header,li,footer{{border-top:1px solid #cdd6d7}}header{{border-top:4px solid #163fff;padding-top:12px}}
header,span,.slot,footer{{font:500 14px/1.5 'IBM Plex Mono',monospace}}h1{{font:450 clamp(43px,7vw,80px)/1.05 Newsreader,Georgia,serif;letter-spacing:-.025em;margin:52px 0 16px}}
p{{margin:0 0 8px;max-width:68ch}}ol{{padding:0;list-style:none;margin:42px 0 0}}li{{display:grid;grid-template-columns:60px 1fr 1.5fr;gap:18px;padding:22px 0;break-inside:avoid}}
h2{{font-size:22px;line-height:1.1;letter-spacing:-.03em;margin:6px 0}}b,small,footer{{font-weight:430;color:#525d64}}span{{color:#a43632}}.REVIEW{{color:#086352}}.slot{{color:#163fff}}footer{{padding:16px 0}}
@media(max-width:670px){{li{{grid-template-columns:42px 1fr;gap:14px}}li>div:last-child{{grid-column:2}}}}</style>
<header>ai-gtm.co &nbsp; / &nbsp; {summary}</header><main><h1>Revenue review</h1>
<p><strong>{report["distinct"]} of {report["expected"]} checks received</strong> · {report["waiting"]} waiting · {report["repeated"]} repeated</p>
<p>Resolve evidence gaps first. Keep held work on hold. Each row needs an owner, including work beyond the meeting’s capacity.</p>
<ol>{''.join(rows)}</ol></main><footer>Local agenda · No approvals or external actions · Amounts can overlap across checks.</footer></html>
"""


def save_new(path, report):
    target = Path(os.path.abspath(path))
    require(target.suffix == ".html" and target.parent.is_dir()
            and not target.is_relative_to(ROOT) and target == target.resolve())
    content = page(report)
    fd = os.open(target, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as out:
        out.write(content)


def main():
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--example", action="store_true", help="Demonstrate a missing check and a duplicate")
    group.add_argument("--files", nargs="+", type=Path, help="Explicit list of supplied decision receipts")
    group.add_argument("--handoff", type=Path, help="Prepare the close agenda from a desk-cuts/1 index")
    cli.add_argument("--owner", help="Exact current seller ID for a private close handoff")
    cli.add_argument("--expect", nargs="+", help="Required workflow names in your priority order")
    cli.add_argument("--slots", type=int, default=3, help="Agenda capacity from 0 to 16")
    cli.add_argument("--html", type=Path, help="Optionally write a new private .html agenda outside this project")
    args = cli.parse_args()
    try:
        if args.handoff:
            require(not args.expect)
            sys.path.insert(0, str(ROOT / "workflows"))
            from close_desk import generate
            report = generate(args.handoff, args.owner, args.html, args.slots)
        else:
            require(args.owner is None)
            report = receipt_agenda(args)
    except (OSError, RuntimeError, TypeError, KeyError, ValueError, ArithmeticError, AttributeError, IndexError):
        if args.handoff:
            print("Check the close index, workspaces, edits, decisions, owner and destination. "
                  "No usable agenda produced.", file=sys.stderr)
        else:
            print("Check the expected list, capacity, output path, receipt edition and mode. "
                  "Use one snapshot per workflow. No usable agenda produced.", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return {"REVIEW": 0, "HOLD": 3, "UNVERIFIED": 4}[report["state"]]


def receipt_agenda(args):
    index = read(INDEX)
    if args.example:
        require(not args.expect)
        expected = index["example"]
        sample = ROOT / "examples" / "agenda"
        inputs = [read(sample / (key + ".json")) for key in expected[:-1]]
        inputs.append(inputs[0])
    else:
        require(args.expect and len(args.files) <= 64)
        expected = args.expect
        inputs = [read(p) for p in args.files]
    report = agenda(index, expected, inputs, args.slots, "example" if args.example else "supplied")
    if args.html:
        save_new(args.html, report)
    return report


if __name__ == "__main__":
    raise SystemExit(main())
