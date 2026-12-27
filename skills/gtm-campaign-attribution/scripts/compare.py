"""Compare two completed local reviews without treating a removed record as a repair."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent


def plain(file):
    if not file.is_file() or file.resolve(strict=True) != file.absolute() or file.stat().st_size > 4194304:
        raise ValueError("Choose a regular input")
    return file


def read_case(folder, recipe, private, review_date):
    if recipe["records"]:
        sys.path.insert(0, str(HERE))
        import revenue_runtime as rt
        import agent
        source = rt.load(plain(folder / "input.json" if folder.is_dir() else folder))
        result = agent.review(source, review_date, True, private_ids=private)
        return result, source["parameters"]
    inputs = [plain(folder / x) for x in recipe["files"]]
    proc = subprocess.run([sys.executable, "-I", "-B", "-S", HERE / "handoff.py", *inputs],
                          stdin=subprocess.DEVNULL, capture_output=True, timeout=90)
    if proc.returncode or proc.stderr:
        raise ValueError("Review the source directory")
    return json.loads(proc.stdout), None


def compare(left, right, recipe, aggregate):
    (a, old), (b, new) = left, right
    if any(r["skill"] != recipe["skill"] or r["authority"] != "none" or r["external_actions"] != 0
           for r in (a, b)):
        raise ValueError("Incompatible reviews")
    header = dict(schema="review-change/1", skill=recipe["skill"], owner=b["owner"], authority="none",
                  external_actions=0, verify=recipe["verify"], protect=recipe["protect"],
                  related=recipe["related"])
    if recipe["records"]:
        if any(r["population"] != "CHECKED" for r in (a, b)):
            diagnostics = {side: {k: r[k] for k in ("issues", "differences", "review_date", "valid_through") if k in r}
                           for side, r in (("before", a), ("after", b)) if r["population"] != "CHECKED"}
            return dict(header, state="UNVERIFIED", basis="UNVERIFIED", diagnostics=diagnostics,
                        next="Reconcile both populations and register dates before comparing.")
        if any(a[k] != b[k] for k in ("scope", "currency")):
            return dict(header, state="HOLD", basis="INCOMPATIBLE", next="Choose a common scope and currency.")
        before, after = ({r["id"]: r for r in item["records"]} for item in (a, b))
        pairs = sorted(before.keys() & after.keys())
        categories = {
            "added": sorted(after.keys()-before.keys()), "removed": sorted(before.keys()-after.keys()),
            "new_holds": [], "cleared": [], "still_held": [], "changed_values": []
        }
        for key in pairs:
            was, now = before[key]["issues"], after[key]["issues"]
            if now:
                categories["still_held" if was else "new_holds"].append(key)
            elif was:
                categories["cleared"].append(key)
            if before[key]["values"] != after[key]["values"]:
                categories["changed_values"].append(key)
        header.update(basis="MATCHED_IDS", as_of=[a["as_of"], b["as_of"]], currency=a["currency"],
                      parameters_changed=old != new, matched=len(pairs),
                      counts={k: len(v) for k, v in categories.items()})
        if not aggregate:
            header["ids"] = categories
        if categories["removed"] or categories["added"]:
            header["basis"] = "CHANGED_POPULATION"
    else:
        header["basis"] = "INDEPENDENT_CASES"
    measures = {k: [a["metrics"][k], b["metrics"][k]] for k in recipe["metrics"]}
    state = "HOLD" if header["basis"] == "CHANGED_POPULATION" else b["state"]
    return dict(header, state=state, before=a["state"], after=b["state"], measures=measures,
                next=("Explain additions and removals before comparing totals."
                      if header["basis"] == "CHANGED_POPULATION" else b["next"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--before", type=Path)
    parser.add_argument("--after", type=Path)
    parser.add_argument("--aggregate", action="store_true", help="Omit record IDs")
    parser.add_argument("--review-date", help="Check both registers on this intended date")
    parser.add_argument("--private", action="store_true", help="Include register discrepancy IDs")
    args = parser.parse_args()
    if args.private and args.aggregate:
        parser.error("Choose either --private or --aggregate")
    if (args.demo and (args.before or args.after)) or (not args.demo and not (args.before and args.after)):
        parser.error("Choose --demo or pair --before with --after")
    try:
        config = json.loads((BASE / "references/decision.json").read_bytes())
        examples = BASE / "examples"
        alternative = examples / ("repaired.json" if config["records"] else "alternate")
        a = read_case(examples if args.demo else args.before, config, args.private, args.review_date)
        b = read_case(alternative if args.demo else args.after, config, args.private, args.review_date)
        result = compare(a, b, config, args.aggregate)
        result["mode"] = "synthetic" if args.demo else "local"
        print(json.dumps(result, allow_nan=False, indent=2))
        return {"REVIEW": 0, "HOLD": 3, "UNVERIFIED": 4}[result["state"]]
    except (ValueError, OSError, TypeError, OverflowError, RecursionError, KeyError, subprocess.SubprocessError):
        parser.error("Check both cases against references/input.md")


if __name__ == "__main__":
    raise SystemExit(main())
