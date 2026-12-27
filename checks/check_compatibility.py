"""Check source behavior and optionally challenge a trusted index without executing its code."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import compatibility as matrix

AMBIGUOUS = "0.5.0-rc.1"


def rejected(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("Unsupported edition or altered bytes accepted")


def source(work):
    assert matrix.VERSION != AMBIGUOUS
    result = matrix.exercise(work)
    assert result["source"]["packs"] == {"roles": 8, "teams": 8}
    assert result["source"]["unknown_decision"] == "REJECTED"
    folder = work / "source/packs/pipeline"
    path = folder / "pack.json"
    before = path.read_bytes()
    check = (matrix.check_pack, folder, "pipeline", matrix.VERSION)
    rejected(matrix.check_pack, folder, "pipeline", matrix.PREVIOUS)
    rejected(matrix.check_pack, folder, "pipeline", AMBIGUOUS)
    path.write_text(json.dumps(dict(matrix.decode(before), schema="revenue-pack/2")), "utf-8")
    rejected(*check)
    path.write_bytes(before)
    (folder / "README.md").write_bytes(b"edited copy")
    rejected(*check)
    receipt = work / "source/decision.json"
    original = receipt.read_bytes()
    other = work / "unknown-edition.json"
    for edition in ("9.9.9", AMBIGUOUS, matrix.PREVIOUS):
        other.write_text(json.dumps(dict(matrix.decode(original), edition=edition)), "utf-8")
        matrix.agenda(matrix.ROOT, other, 2)
    assert receipt.read_bytes() == original


def index_challenges(work, location, digest):
    folder = Path(location).resolve()
    matrix.verify(folder, digest, index_only=True)
    for name in (matrix.SCHEMA, matrix.PAIRS):
        (work / name).write_bytes((folder / name).read_bytes())
    raw = (folder / matrix.INDEX).read_bytes()
    with patch.object(matrix.subprocess, "run", side_effect=AssertionError("Index command executed")):
        for case in ("edition", "ambiguous", "schema", "shell", "program", "receipt",
                     "old_hub", "mixed_hub", "missing_hub", "mixed_companion"):
            index = matrix.decode(raw)
            if case == "edition":
                index["version"] = "9.9.9"
            elif case == "ambiguous":
                index["version"] = AMBIGUOUS
            elif case == "schema":
                index["schema"] = "gtm-release/99"
            elif case == "shell":
                index["products"][0]["argv"][-1] = "--example && echo unsafe"
            elif case == "program":
                index["pairs"][0]["before"]["argv"][0] = "other"
            else:
                # Rehash each mutation so the verifier must inspect the receipt itself.
                pairs = matrix.decode((folder / matrix.PAIRS).read_bytes())
                before = pairs["quality"]["before"]
                tasks = before["tasks"]
                hub = next(t for t in tasks if t["tool"] == "revenue-skills")
                if case == "receipt":
                    before["schema"] = "decision-replay/99"
                elif case == "old_hub":
                    hub["edition"] = AMBIGUOUS
                elif case == "mixed_hub":
                    hub["revision"] = "0" * 64
                elif case == "missing_hub":
                    tasks.remove(hub)
                else:
                    next(t for t in tasks if t["tool"] == "crm-diff")["edition"] = matrix.VERSION
                changed = json.dumps(pairs).encode()
                (work / matrix.PAIRS).write_bytes(changed)
                index["receipts_sha256"] = matrix.pin(changed)
            data = json.dumps(index).encode()
            (work / matrix.INDEX).write_bytes(data)
            rejected(matrix.verify, work, matrix.pin(data), True)
    assert (folder / matrix.INDEX).read_bytes() == raw


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--index", action="append", nargs=2, metavar=("DIRECTORY", "SHA256"), default=[])
    args = cli.parse_args()
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        source(root)
        for i, spec in enumerate(args.index):
            work = root / str(i)
            work.mkdir()
            index_challenges(work, *spec)
    print(f"Verified local decisions, all packs, refusals and {len(args.index)} release indexes.")
