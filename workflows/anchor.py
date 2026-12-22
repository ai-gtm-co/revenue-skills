"""Locate a reviewed sentence without echoing the source document or deciding whether it is true."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from library import ROOT, checked, INVENTORY, plain, rt, skill

NAME = "gtm-quote-anchor"


def locate(body, sentence):
    runner, schema = skill(NAME)
    properties = schema["properties"]["tables"]["properties"]["anchors"]["items"]["properties"]
    for text in (body, sentence):
        rt.validate(text, properties["body"], "input")
    first = body.find(sentence)
    if first < 0 or first != body.rfind(sentence):
        raise ValueError("Ambiguous sentence")
    summary = dict(start=first, end=first + len(sentence),
                   body_hash=runner.digest(body), quote_hash=runner.digest(sentence))
    # Only exercise structural checks here. No claim of independent context or access verification.
    candidate = dict(summary, id="local", body=body, context_ok=False)
    rows, _ = runner.evaluate({"anchors": [candidate]}, {}, None)
    if rows[0]["issues"] != ["REVIEW_CONTEXT"]:
        raise ValueError("Invalid anchor")
    return dict(schema="anchor-proposal/1", authority="none", context_ok=False, **summary)


def line(path):
    file = plain(path)
    if file.stat().st_size > 4096:
        raise ValueError("Use a short note")
    raw = file.read_bytes().decode("utf8")
    # Remove at most one record delimiter. Never strip spaces or Unicode marks.
    return raw.removesuffix("\r\n") if raw.endswith("\r\n") else raw.removesuffix("\n")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--files", nargs=2, type=Path, metavar=("NOTE", "SENTENCE"))
    args = cli.parse_args()
    try:
        if args.demo:
            path = ROOT / "skills" / NAME / "examples/repaired.json"
            checked(path, INVENTORY["units"][NAME]["files"])
            body = rt.load(path)["tables"]["anchors"][0]["body"]
            result = locate(body, "Pilot access begins in April.")
        else:
            result = locate(*map(line, args.files))
        print(json.dumps(result, indent=2))
    except (KeyError, ValueError, OSError, TypeError):
        cli.error("Use one short UTF-8 note and a unique, complete sentence from it.")


if __name__ == "__main__":
    main()
